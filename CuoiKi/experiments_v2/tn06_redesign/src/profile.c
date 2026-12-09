#include "profile.h"

#include <omp.h>

/* V5 tile geometry, SIMD reduction, private carries and double buffer.
 * Compare with the sealed tiled.inc specialization before changing this worker. */
void sampled_scan(const elem_t *in, elem_t *out, size_t n, scan_ws *ws,
                  size_t parity, int coarse, clock_reader read_clock, tile_record *records)
{
    typedef struct {
        elem_t value;
        unsigned char pad[CACHE_LINE - sizeof(elem_t)];
    } slot;
    _Static_assert(sizeof(slot) == CACHE_LINE, "Unexpected scratch stride");
    _Alignas(CACHE_LINE) slot parts[2][EXP_MAX_THREADS];
    const size_t block = ws->block;

    #pragma omp parallel
    {
        const int p = omp_get_num_threads(), thread = omp_get_thread_num();
        const size_t tile = block * (size_t)p;
        const size_t tile_count = (n + tile - 1) / tile;
        unsigned buffer = 0;
        elem_t carry = 0;
        for (size_t base = 0, index = 0; base < n; base += tile, ++index) {
            const int selected = index % 2 == parity;
            double points[5] = {0};
            if (selected) points[0] = read_clock();
            const size_t start = base + (size_t)thread * block;
            const size_t lo = start < n ? start : n;
            const size_t hi = block < n - lo ? lo + block : n;
            elem_t sum = 0;
            #pragma omp simd reduction(+:sum)
            for (size_t i = lo; i < hi; ++i) sum += in[i];
            parts[buffer][thread].value = sum;
            if (selected && !coarse) points[1] = read_clock();
            #pragma omp barrier
            if (selected && !coarse) points[2] = read_clock();
            elem_t offset = carry, total = 0;
            for (int j = 0; j < p; ++j) {
                const elem_t value = parts[buffer][j].value;
                if (j < thread) offset += value;
                total += value;
            }
            carry += total;
            if (selected) points[3] = read_clock();
            sum = offset;
            for (size_t i = lo; i < hi; ++i) {
                sum += in[i];
                out[i] = sum;
            }
            if (selected) {
                points[4] = read_clock();
                tile_record *sample = &records[(size_t)thread * tile_count + index];
                for (size_t j = 0; j < 5; ++j) sample->point[j] = points[j];
                sample->recorded = 1;
            }
            buffer ^= 1;
        }
    }
}
