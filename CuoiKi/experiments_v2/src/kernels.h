#ifndef EXPERIMENT_KERNELS_H
#define EXPERIMENT_KERNELS_H

#include "scan.h"

#define EXP_MAX_THREADS 16
#define EXP_MAX_N ((size_t)1 << 27)

typedef struct {
    double reduce, offset, scan, barrier, elapsed;
} thread_phases;

extern const scan_algo ABLATIONS[];
extern const size_t ABLATION_COUNT;
void scan_profile(const elem_t *in, elem_t *out, size_t n, scan_ws *ws,
                  thread_phases phases[EXP_MAX_THREADS]);

typedef size_t (*compact_fn)(const elem_t *, elem_t *, size_t, elem_t *, elem_t *, scan_ws *);
extern const char *const COMPACT_NAMES[];
extern const compact_fn COMPACT_KERNELS[];
enum { COMPACT_COUNT = 3 };

uint64_t mix64(uint64_t value);
size_t compact_input(elem_t *in, size_t n, unsigned percent, uint64_t seed);

#endif
