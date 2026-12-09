#include "profile.h"
#include "team.h"

#include <errno.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>

enum { MAX_PAIRS = 24, MAX_BATCH = 32 };
enum method { V5, COARSE, COARSE_SHAM, FINE };

static unsigned long number(const char *text, unsigned long maximum)
{
    char *end;
    errno = 0;
    unsigned long result = strtoul(text, &end, 10);
    if (errno || *text < '0' || *text > '9' || *end || !result || result > maximum) exit(2);
    return result;
}

static int correct(const elem_t *in, const elem_t *out, size_t n)
{
    elem_t total = 0;
    for (size_t i = 0; i < n; ++i) {
        total += in[i];
        if (out[i] != total) return 0;
    }
    return out[n] == INT64_MIN;
}

static double measure(enum method method, scan_fn v5, const elem_t *in, elem_t *out,
                      size_t n, scan_ws *ws, size_t pair, size_t batch, size_t records_per_call,
                      tile_record *records)
{
    double begin;
    if (method == V5) {
        begin = omp_get_wtime();
        for (size_t k = 0; k < batch; ++k) v5(in, out, n, ws);
    } else {
        const int coarse = method != FINE;
        clock_reader reader = method == COARSE_SHAM ? sham_clock : omp_get_wtime;
        begin = omp_get_wtime();
        for (size_t k = 0; k < batch; ++k)
            sampled_scan(in, out, n, ws, (pair + k) % 2, coarse, reader, records + k * records_per_call);
    }
    return omp_get_wtime() - begin;
}

static void print_tiles(size_t pair, char label, size_t batch, const tile_record *records, int p, size_t tiles)
{
    for (size_t k = 0; k < batch; ++k) {
        for (int thread = 0; thread < p; ++thread) {
            for (size_t tile = 0; tile < tiles; ++tile) {
                const tile_record *r = &records[(k * (size_t)p + (size_t)thread) * tiles + tile];
                if (!r->recorded) continue;
                printf("TILE,%zu,%c,%zu,%d,%zu,%.17g,%.17g,%.17g,%.17g,%.17g\n",
                       pair, label, k, thread, tile, r->point[0], r->point[1], r->point[2], r->point[3], r->point[4]);
            }
        }
    }
}

int main(int argc, char **argv)
{
    if (argc != 9) {
        fprintf(stderr, "usage: paired n p B K AA|AM3|AM3SHAM|AM2 single|grouped|interleaved schedule technical|study\n");
        return 2;
    }
    const size_t n = number(argv[1], EXP_MAX_N), block = number(argv[3], 1u << 20);
    const int p = (int)number(argv[2], EXP_MAX_THREADS);
    const size_t batch = number(argv[4], MAX_BATCH);
    enum method variant;
    if (!strcmp(argv[5], "AA")) variant = V5;
    else if (!strcmp(argv[5], "AM3")) variant = COARSE;
    else if (!strcmp(argv[5], "AM3SHAM")) variant = COARSE_SHAM;
    else if (!strcmp(argv[5], "AM2")) variant = FINE;
    else return 2;
    const int single = !strcmp(argv[6], "single"), grouped = !strcmp(argv[6], "grouped");
    const int technical = !strcmp(argv[8], "technical");
    if ((!single && !grouped && strcmp(argv[6], "interleaved")) ||
        (!technical && strcmp(argv[8], "study")) || (!technical && variant != V5)) return 2;
    const char *schedule = argv[7];
    const size_t pairs = strlen(schedule);
    if (!pairs || pairs > MAX_PAIRS || strspn(schedule, "AB") != pairs || (single && pairs != 1)) return 2;
    if (grouped && strspn(schedule,schedule[0] == 'A' ? "A" : "B") != pairs) return 2;
    scan_fn v5 = NULL;
    for (size_t i = 0; i < ABLATION_COUNT; ++i)
        if (!strcmp(ABLATIONS[i].name, "v5")) v5 = ABLATIONS[i].fn;
    if (!v5) return 2;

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
    const size_t records_per_call = tiles * (size_t)p;
    const size_t stride = batch * records_per_call;
    tile_record *records = NULL;
    if (variant != V5) {
        const size_t bytes = (pairs*2 + 1) * stride * sizeof(*records);
        records = aligned_alloc(CACHE_LINE, bytes);
        if (!records) return 2;
        memset(records, 0, bytes);
    }
    team_report team;
    observe_team(&team, p, 1);
    v5(in, out, n, &ws);
    if (!finish_observing(1) || team.actual != p || team.regions != 1 || !correct(in, out, n)) return 3;
    if (variant == V5) v5(in, out, n, &ws);
    else sampled_scan(in, out, n, &ws, 0, variant != FINE, variant == COARSE_SHAM ? sham_clock : omp_get_wtime, records);
    if (!correct(in, out, n)) return 4;

    struct rusage before, after;
    if (getrusage(RUSAGE_SELF, &before)) return 2;
    double times[2*MAX_PAIRS];
    char labels[2*MAX_PAIRS];
    size_t keys[2*MAX_PAIRS];
    const size_t units = single ? 1 : 2*pairs;
    for (size_t position = 0; position < units; ++position) {
        const size_t pair = grouped ? position % pairs : position / 2;
        const size_t side = grouped ? position / pairs : position % 2;
        const char label = side == 0 ? schedule[pair] : ('A' + 'B' - schedule[pair]);
        const enum method method = label == 'A' ? V5 : variant;
        if (technical)
            for (size_t i = 0; i < n; ++i) out[i] = INT64_MIN;
        tile_record *slot = method == V5 ? NULL : records + (position + 1) * stride;
        times[position] = measure(method,v5,in,out,n,&ws,pair,batch,records_per_call,slot);
        labels[position] = label;
        keys[position] = pair;
        if ((technical || position + 1 == units) && !correct(in, out, n)) return 4;
    }
    if (getrusage(RUSAGE_SELF, &after)) return 2;
    printf("TEAM,%d,%d\n",team.actual,team.regions);
    print_affinity(&team);
    printf("USAGE,%ld,%ld,%ld,%ld,%ld\n", after.ru_maxrss, after.ru_majflt-before.ru_majflt,
           after.ru_minflt-before.ru_minflt, after.ru_nvcsw-before.ru_nvcsw, after.ru_nivcsw-before.ru_nivcsw);
    printf("TICK,%.17g\n",omp_get_wtick());
    for (size_t pos = 0; pos < units; ++pos) {
        printf("UNIT,%zu,%zu,%c,%zu,%.17g\n", pos,keys[pos],labels[pos],batch,times[pos]);
        if (variant != V5 && labels[pos] == 'B') print_tiles(keys[pos],labels[pos],batch,records+(pos+1)*stride,p,tiles);
    }
    free(records);
    free(in);
    free(out);
    return 0;
}
