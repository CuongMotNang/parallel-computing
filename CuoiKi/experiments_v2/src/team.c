#include "team.h"
#include <omp.h>
#include <stdio.h>

/* The driver calls kernels serially. Probe the actual GCC/libgomp regions
 * during the first warm-up. Timed calls go directly to libgomp. */
static team_report *observation;
static int requested, affinity;

typedef struct {
    void (*work)(void *);
    void *data;
} region;

void __real_GOMP_parallel(void (*work)(void *), void *data, unsigned threads, unsigned flags);

static void observed_region(void *arg)
{
    const region *call = arg;
    const int t = omp_get_thread_num();
    if (t == 0) {
        observation->actual = omp_get_num_threads();
        observation->mismatch |= observation->actual != requested;
    }
    if (affinity && observation->regions == 0 && t < EXP_MAX_THREADS) {
        observation->threads[t].place = omp_get_place_num();
        observation->threads[t].cpu = sched_getcpu();
        observation->threads[t].affinity_ok =
            sched_getaffinity(0, sizeof(cpu_set_t), &observation->threads[t].mask) == 0;
    }
    call->work(call->data);
}

void __wrap_GOMP_parallel(void (*work)(void *), void *data, unsigned threads, unsigned flags)
{
    if (!observation) {
        __real_GOMP_parallel(work, data, threads, flags);
        return;
    }
    region call = {work, data};
    __real_GOMP_parallel(observed_region, &call, threads, flags);
    ++observation->regions;
}

void observe_team(team_report *report, int expected, int capture_affinity)
{
    *report = (team_report){.actual = 1};
    requested = expected;
    affinity = capture_affinity;
    observation = report;
}

int finish_observing(int parallel_expected)
{
    const int ok = !observation->mismatch &&
                   (parallel_expected ? observation->regions > 0 : observation->regions == 0);
    observation = NULL;
    return ok;
}

void print_affinity(const team_report *report)
{
    printf("PLACES,%d,%d\n", omp_get_num_places(), omp_get_proc_bind());
    for (int place = 0; place < omp_get_num_places(); ++place) {
        const int count = omp_get_place_num_procs(place);
        int ids[count > 0 ? count : 1];
        omp_get_place_proc_ids(place, ids);
        printf("PLACE,%d,", place);
        for (int i = 0; i < count; ++i) printf("%s%d", i ? "|" : "", ids[i]);
        putchar('\n');
    }
    for (int t = 0; t < report->actual; ++t) {
        printf("AFFINITY,%d,%d,%d,%d,", t, report->threads[t].place,
               report->threads[t].cpu, report->threads[t].affinity_ok);
        const char *separator = "";
        for (int cpu = 0; cpu < CPU_SETSIZE; ++cpu) {
            if (!report->threads[t].affinity_ok || !CPU_ISSET(cpu, &report->threads[t].mask))
                continue;
            printf("%s%d", separator, cpu);
            separator = "|";
        }
        putchar('\n');
    }
}
