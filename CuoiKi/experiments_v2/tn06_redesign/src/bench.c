#include "profile.h"
#include "team.h"

#include <errno.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>

static unsigned long number(const char *str, unsigned long max)
{
    char *end;
    errno = 0;
    unsigned long v = strtoul(str, &end, 10);
    if (errno || *str < '0' || *str > '9' || *end || !v || v > max) {
        fprintf(stderr, "Invalid positive integer: %s\n", str);
        exit(2);
    }
    return v;
}

static int correct(const elem_t *in, const elem_t *out, size_t n)
{
    elem_t sum = 0;
    for (size_t i = 0; i < n; ++i) {
        sum += in[i];
        if (out[i] != sum) {
            fprintf(stderr, "Wrong prefix at %zu\n", i);
            return 0;
        }
    }
    return 1;
}

int main(int argc, char **argv)
{
    if (argc != 7 || strlen(argv[1]) != 2 || argv[1][0] != 'M' ||
        argv[1][1] < '0' || argv[1][1] > '4' || (strcmp(argv[6], "technical") && strcmp(argv[6], "pilot"))) {
        fprintf(stderr, "usage: bench M0..M4 n p B reps technical|pilot\n");
        return 2;
    }
    const int method = argv[1][1] - '0';
    const size_t n = number(argv[2], EXP_MAX_N), block = number(argv[4], 1u << 20);
    const int p = (int)number(argv[3], EXP_MAX_THREADS), reps = (int)number(argv[5], 30);
    const int technical = !strcmp(argv[6], "technical");
    scan_fn baseline = NULL;
    for (size_t i = 0; i < ABLATION_COUNT; ++i)
        if (!strcmp(ABLATIONS[i].name, "v5")) baseline = ABLATIONS[i].fn;
    if (!baseline) return 2;
    omp_set_dynamic(0);
    omp_set_num_threads(p);
    scan_ws ws = {.block = block};
    elem_t *in = alloc_elems(n), *out = alloc_elems(n + 1);
    out[n] = INT64_MIN;
    #pragma omp parallel for schedule(static)
    for (size_t i = 0; i < n; ++i) {
        in[i] = (elem_t)(mix64(2026 + i) % 2001) - 1000;
        out[i] = 0;
    }
    const size_t tiles = (n + block * (size_t)p - 1) / (block * (size_t)p);
    const size_t records_per_rep = tiles * (size_t)p;
    tile_record *records = NULL;
    if (method >= 2) {
        records = aligned_alloc(CACHE_LINE, ((size_t)reps + 2) * records_per_rep * sizeof(*records));
        if (!records) return 2;
        /* Fault in and clear the storage before the measurements. */
        memset(records, 0, ((size_t)reps + 2) * records_per_rep * sizeof(*records));
    }
    double elapsed[30];
    thread_phases phase[32][EXP_MAX_THREADS];
    memset(phase, 0, sizeof phase);
    struct rusage before, after;
    team_report team;
    for (int rep = -2; rep < reps; ++rep) {
        if (technical)
            for (size_t i = 0; i < n; ++i) out[i] = INT64_MIN;
        if (rep == -2) observe_team(&team, p, 1);
        if (rep == 0 && getrusage(RUSAGE_SELF, &before)) return 2;
        const double start = rep >= 0 ? omp_get_wtime() : 0.0;
        if (method == 0) baseline(in, out, n, &ws);
        else if (method == 1) scan_profile(in, out, n, &ws, phase[rep + 2]);
        else sampled_scan(in, out, n, &ws, (size_t)(rep + 2) % 2, method == 3,
                          method == 4 ? sham_clock : omp_get_wtime,
                          records + (size_t)(rep + 2) * records_per_rep);
        if (rep >= 0) elapsed[rep] = omp_get_wtime() - start;
        if (rep == -2 && (!finish_observing(1) || team.actual != p || team.regions != 1)) return 3;
        if (rep == reps - 1 && getrusage(RUSAGE_SELF, &after)) return 2;
        if ((technical || rep == -2 || rep == reps - 1) &&
            (out[n] != INT64_MIN || !correct(in, out, n))) return 4;
    }
    printf("TEAM,%d,%d\n", team.actual, team.regions);
    print_affinity(&team);
    printf("USAGE,%ld,%ld,%ld,%ld,%ld\n", after.ru_maxrss, after.ru_majflt - before.ru_majflt,
           after.ru_minflt - before.ru_minflt, after.ru_nvcsw - before.ru_nvcsw,
           after.ru_nivcsw - before.ru_nivcsw);
    printf("TICK,%.17g\n", omp_get_wtick());
    for (int rep = 0; rep < reps; ++rep) {
        printf("TIME,%d,%.17g\n", rep, elapsed[rep]);
        for (int thread = 0; thread < p; ++thread) {
            if (method == 1) {
                const thread_phases a = phase[rep + 2][thread];
                printf("M1,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g\n",
                       rep, thread, a.reduce, a.barrier, a.offset, a.scan, a.elapsed);
            }
            if (method < 2) continue;
            for (size_t tile = 0; tile < tiles; ++tile) {
                const tile_record *r = &records[(size_t)(rep + 2) * records_per_rep + (size_t)thread * tiles + tile];
                if (r->recorded)
                    printf("TILE,%d,%d,%zu,%.17g,%.17g,%.17g,%.17g,%.17g\n", rep, thread, tile,
                           r->point[0], r->point[1], r->point[2], r->point[3], r->point[4]);
            }
        }
    }
    free(records);
    free(in);
    free(out);
    return 0;
}
