#ifndef TN06_REDESIGN_PROFILE_H
#define TN06_REDESIGN_PROFILE_H

#include "kernels.h"

typedef double (*clock_reader)(void);
typedef struct {
    _Alignas(CACHE_LINE) double point[5];
    unsigned recorded;
} tile_record;
_Static_assert(sizeof(tile_record) == CACHE_LINE, "Sample records must occupy one cache line");

double sham_clock(void);
void sampled_scan(const elem_t *in, elem_t *out, size_t n, scan_ws *ws,
                  size_t parity, int coarse, clock_reader read_clock, tile_record *records);

#endif
