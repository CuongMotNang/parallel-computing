#ifndef EXPERIMENT_TEAM_H
#define EXPERIMENT_TEAM_H

#include "kernels.h"
#include <sched.h>

typedef struct {
    int actual, regions, mismatch;
    struct {
        int place, cpu, affinity_ok;
        cpu_set_t mask;
    } threads[EXP_MAX_THREADS];
} team_report;

void observe_team(team_report *report, int expected, int capture_affinity);
int finish_observing(int parallel_expected);
void print_affinity(const team_report *report);

#endif
