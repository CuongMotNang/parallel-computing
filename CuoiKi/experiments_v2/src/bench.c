#include "team.h"

#include <errno.h>
#include <limits.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>

#define MAX_REPS 30

static uint64_t number(const char *value, uint64_t max, const char *name)
{
    char *end;
    errno = 0;
    unsigned long long parsed = strtoull(value, &end, 10);
    if (errno || *value < '0' || *value > '9' || *end || parsed > max) {
        fprintf(stderr, "Invalid %s: %s\n", name, value);
        exit(EXIT_FAILURE);
    }
    return parsed;
}

static int validate_output(const elem_t *in, const elem_t *out, size_t n,
                           int compact, int copy, size_t kept, size_t expected_kept)
{
    if (compact && kept != expected_kept) {
        fprintf(stderr, "Wrong kept count: %zu instead of %zu\n", kept, expected_kept);
        return 0;
    }
    elem_t sum = 0;
    size_t k = 0;
    for (size_t i = 0; i < n; ++i) {
        elem_t expected = in[i];
        if (compact) {
            if (!(in[i] > 0 && in[i] % 3 == 0)) continue;
            if (k >= kept) return 0;
        } else if (!copy) {
            sum += in[i];
            expected = sum;
        }
        if (out[k] != expected) {
            fprintf(stderr, "Wrong output at %zu (input position %zu)\n", k, i);
            return 0;
        }
        ++k;
    }
    return k == (compact ? kept : n);
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "--openmp")) {
        printf("%d\n", _OPENMP);
        return 0;
    }
    if (argc != 10) {
        fprintf(stderr, "bench KIND ALGO N THREADS BLOCK REPS SEED RETENTION AFFINITY\n");
        return 1;
    }
    const char *kind = argv[1], *name = argv[2];
    const size_t n = number(argv[3], EXP_MAX_N, "n");
    const int p = (int)number(argv[4], EXP_MAX_THREADS, "threads");
    const size_t block = number(argv[5], 1u << 20, "block");
    const int reps = (int)number(argv[6], MAX_REPS, "reps");
    const uint64_t seed = number(argv[7], UINT64_MAX, "seed");
    const unsigned retention = (unsigned)number(argv[8], 100, "retention");
    const int affinity = (int)number(argv[9], 1, "affinity");
    if (!n || !p || !block || !reps) {
        fprintf(stderr, "n, threads, block, and reps must be positive\n");
        return 1;
    }

    const int profiling = !strcmp(kind, "profile");
    const int compact = !strcmp(kind, "compact");
    scan_fn scan = NULL;
    compact_fn filter = NULL;
    if (!strcmp(kind, "scan")) {
        const scan_algo *algo = scan_find(name);
        if (algo) scan = algo->fn;
    } else if (!strcmp(kind, "ablation")) {
        for (size_t i = 0; i < ABLATION_COUNT; ++i)
            if (!strcmp(ABLATIONS[i].name, name)) scan = ABLATIONS[i].fn;
    } else if (compact) {
        for (size_t i = 0; i < COMPACT_COUNT; ++i)
            if (!strcmp(COMPACT_NAMES[i], name)) filter = COMPACT_KERNELS[i];
    }
    if ((!profiling && !scan && !filter) || (profiling && strcmp(name, "blocked_opt_profile"))) {
        fprintf(stderr, "Unknown benchmark: %s %s\n", kind, name);
        return 1;
    }
    const int serial = scan == scan_seq || (compact && filter == COMPACT_KERNELS[0]);
    if (serial && p != 1) {
        fprintf(stderr, "The sequential benchmark requires p=1\n");
        return 1;
    }
    omp_set_dynamic(0);
    omp_set_num_threads(p);
    scan_ws ws = {.block = block};
    if (scan == scan_hillis_steele || scan == scan_blelloch) {
        ws.tmp_cap = scan == scan_blelloch ? next_pow2(n) : n;
        ws.tmp = alloc_elems(ws.tmp_cap);
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < ws.tmp_cap; ++i) ws.tmp[i] = 0;
    }
    elem_t *in = alloc_elems(n), *out = alloc_elems(n);
    const int par3 = compact && filter == COMPACT_KERNELS[1];
    elem_t *flag = par3 ? alloc_elems(n) : NULL;
    elem_t *pos = par3 ? alloc_elems(n) : NULL;
    #pragma omp parallel for schedule(static)
    for (size_t i = 0; i < n; ++i) {
        in[i] = compact ? 0 : (elem_t)(mix64(seed + i) % 2001) - 1000;
        out[i] = 0;
        if (par3) {
            flag[i] = 0;
            pos[i] = 0;
        }
    }
    const size_t expected_kept = compact ? compact_input(in, n, retention, seed) : 0;
    team_report team;
    double elapsed[MAX_REPS];
    thread_phases phases[MAX_REPS][EXP_MAX_THREADS];
    thread_phases warm_phases[EXP_MAX_THREADS];
    struct rusage before, after;
    size_t kept = 0;

    for (int r = -2; r < reps; ++r) {
        if (r == -2) observe_team(&team, p, affinity);
        if (r == 0 && getrusage(RUSAGE_SELF, &before)) return 2;
        const double start = r >= 0 ? omp_get_wtime() : 0;
        if (compact) kept = filter(in, out, n, flag, pos, &ws);
        else if (profiling) scan_profile(in, out, n, &ws, r >= 0 ? phases[r] : warm_phases);
        else scan(in, out, n, &ws);
        if (r >= 0) elapsed[r] = omp_get_wtime() - start;
        if (r == -2 && !finish_observing(!serial)) {
            fprintf(stderr, "Unexpected team: requested=%d observed=%d regions=%d\n",
                    p, team.actual, team.regions);
            return 2;
        }
        if (r == reps - 1 && getrusage(RUSAGE_SELF, &after)) return 2;
        if ((r == -2 || r == reps - 1) &&
            !validate_output(in, out, n, compact, scan == kernel_copy, kept, expected_kept))
            return 2;
        if (compact && kept != expected_kept) return 2;
    }

    printf("TEAM,%d,%d\n", team.actual, team.regions);
    printf("USAGE,%ld,%ld,%ld\n", after.ru_maxrss, after.ru_majflt - before.ru_majflt,
           after.ru_minflt - before.ru_minflt);
    for (int r = 0; r < reps; ++r) {
        printf("TIME,%d,%.17g,%zu\n", r, elapsed[r], kept);
        if (profiling)
            for (int t = 0; t < team.actual; ++t) {
                const thread_phases s = phases[r][t];
                printf("PHASE,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g\n", r, t,
                       s.reduce, s.offset, s.scan, s.barrier, s.elapsed);
            }
    }
    if (affinity) print_affinity(&team);
    scan_ws_destroy(&ws);
    free(in);
    free(out);
    free(flag);
    free(pos);
    return 0;
}
