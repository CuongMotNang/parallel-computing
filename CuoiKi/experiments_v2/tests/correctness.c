#include "team.h"

#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned checks, passed;

static void record(int ok, const char *name, size_t n, int p, size_t b, uint64_t scenario)
{
    ++checks;
    passed += !!ok;
    if (!ok)
        fprintf(stderr, "FAIL %s n=%zu p=%d B=%zu scenario=%llu\n",
                name, n, p, b, (unsigned long long)scenario);
}

static void check_scan(const scan_algo *algo, const elem_t *in, elem_t *out,
                       const elem_t *ref, size_t n, int p, scan_ws *ws, uint64_t scenario)
{
    for (size_t i = 0; i <= n; ++i) out[i] = INT64_MIN;
    team_report team;
    observe_team(&team, p, 0);
    algo->fn(in, out, n, ws);
    const int expected_parallel = algo->fn == kernel_copy || (n && algo->fn != scan_seq);
    const int team_ok = finish_observing(expected_parallel);
    const elem_t *expected = algo->is_scan ? ref : in;
    record(team_ok && out[n] == INT64_MIN && !memcmp(out, expected, n * sizeof(*out)),
           algo->name, n, p, ws->block, scenario);
}

static void check_profile(const elem_t *in, elem_t *out, const elem_t *ref,
                          size_t n, int p, scan_ws *ws, uint64_t scenario)
{
    for (size_t i = 0; i <= n; ++i) out[i] = INT64_MIN;
    thread_phases phases[EXP_MAX_THREADS] = {0};
    team_report team;
    observe_team(&team, p, 0);
    scan_profile(in, out, n, ws, phases);
    const int team_ok = finish_observing(n > 0);
    int timing_ok = 1;
    for (int t = 0; t < p && n; ++t)
        timing_ok &= phases[t].reduce >= 0 && phases[t].offset >= 0 &&
                     phases[t].scan >= 0 && phases[t].barrier >= 0 && phases[t].elapsed > 0;
    record(team_ok && timing_ok && out[n] == INT64_MIN && !memcmp(out, ref, n * sizeof(*out)),
           "profile", n, p, ws->block, scenario);
}

int main(void)
{
    const int threads[] = {1, 2, 3, 4, 6, 7, 8, 10, 12, 14, 16};
    const size_t sizes[] = {0, 1, 2, 5, 11, 16, 17, 37, 97, 257, 1031, 4099};
    const size_t blocks[] = {1, 3, 128, DEFAULT_BLOCK};
    const unsigned ratios[] = {0, 10, 25, 50, 75, 100};
    omp_set_dynamic(0);

    for (size_t ti = 0; ti < sizeof(threads) / sizeof(*threads); ++ti) {
        const int p = threads[ti];
        omp_set_num_threads(p);
        for (size_t si = 0; si < sizeof(sizes) / sizeof(*sizes); ++si) {
            const size_t n = sizes[si];
            elem_t *in = alloc_elems(n), *out = alloc_elems(n + 1), *ref = alloc_elems(n);
            scan_ws ws = scan_ws_create(n, DEFAULT_BLOCK);
            for (unsigned pattern = 0; pattern < 7; ++pattern) {
                for (size_t i = 0; i < n; ++i) {
                    const elem_t v = (elem_t)(i % 999) + 1;
                    switch (pattern) {
                        case 0: in[i] = 0; break;
                        case 1: in[i] = -v; break;
                        case 2: in[i] = v; break;
                        case 3: in[i] = (i % 2) ? v : -v; break;
                        default:
                            in[i] = (elem_t)(mix64(pattern * UINT64_C(2026) + i) % 2001) - 1000;
                    }
                }
                scan_seq(in, ref, n, NULL);
                ws.block = DEFAULT_BLOCK;
                for (int a = 0; a < SCAN_NALGOS; ++a)
                    check_scan(&SCAN_ALGOS[a], in, out, ref, n, p, &ws, pattern);
                /* Cover short, empty, and partial blocks without excessive barriers. */
                for (size_t b = n > 257 ? 2 : 0; b < sizeof(blocks) / sizeof(*blocks); ++b) {
                    ws.block = blocks[b];
                    for (size_t a = 0; a < ABLATION_COUNT; ++a)
                        check_scan(&ABLATIONS[a], in, out, ref, n, p, &ws, pattern);
                    check_profile(in, out, ref, n, p, &ws, pattern);
                }
            }
            elem_t *flag = alloc_elems(n), *pos = alloc_elems(n);
            ws.block = 3;
            for (size_t j = 0; j < sizeof(ratios) / sizeof(*ratios); ++j) {
                for (uint64_t seed = 2026; seed < 2028; ++seed) {
                    const size_t target = compact_input(in, n, ratios[j], seed);
                    const size_t kept = COMPACT_KERNELS[0](in, ref, n, NULL, NULL, &ws);
                    for (int a = 0; a < COMPACT_COUNT; ++a) {
                        for (size_t i = 0; i <= n; ++i) out[i] = INT64_MIN;
                        team_report team;
                        observe_team(&team, p, 0);
                        const size_t count = COMPACT_KERNELS[a](in, out, n, flag, pos, &ws);
                        const int team_ok = finish_observing(a != 0);
                        record(team_ok && count == kept && kept == target &&
                               !memcmp(out, ref, kept * sizeof(*out)) && out[kept] == INT64_MIN,
                               COMPACT_NAMES[a], n, p, ws.block, ratios[j] * 10000 + seed);
                    }
                }
            }
            free(flag);
            free(pos);
            scan_ws_destroy(&ws);
            free(in);
            free(out);
            free(ref);
        }
    }

    /* Reuse one workspace/output, change input and tile geometry between calls. */
    for (unsigned r = 0; r < 32; ++r) {
        const size_t capacity = 16 * DEFAULT_BLOCK + 17;
        const size_t n = r < 2 ? capacity : 131 + r;
        const int p = threads[r % (sizeof(threads) / sizeof(*threads))];
        omp_set_num_threads(r < 2 ? 16 : p);
        /* Persistent scratch is deliberately exercised across alternating extents. */
        static elem_t in[16 * DEFAULT_BLOCK + 17];
        static elem_t out[16 * DEFAULT_BLOCK + 18];
        static elem_t ref[16 * DEFAULT_BLOCK + 17];
        static scan_ws ws;
        ws.block = r < 2 ? DEFAULT_BLOCK : 1 + r % 7;
        for (size_t i = 0; i < n; ++i) in[i] = (elem_t)(mix64(r + i) % 401) - 200;
        scan_seq(in, ref, n, NULL);
        check_scan(scan_find("blocked_opt"), in, out, ref, n, omp_get_max_threads(), &ws, r);
        check_scan(&ABLATIONS[5], in, out, ref, n, omp_get_max_threads(), &ws, r);
    }
    printf("Extended: %u/%u PASS\n", passed, checks);
    return passed != checks;
}
