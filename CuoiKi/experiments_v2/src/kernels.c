#include "kernels.h"
#include <omp.h>

#define KERNEL tiled_v1
#define TILING 1
#define PADDED 0
#define EXPLICIT_SIMD 0
#define PRIVATE_OFFSETS 0
#define DOUBLE_BUFFER 0
#define PROFILE 0
#include "tiled.inc"

#define KERNEL tiled_v2
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 0
#define PRIVATE_OFFSETS 0
#define DOUBLE_BUFFER 0
#define PROFILE 0
#include "tiled.inc"

#define KERNEL tiled_v3
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 0
#define DOUBLE_BUFFER 0
#define PROFILE 0
#include "tiled.inc"

#define KERNEL tiled_v4
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 1
#define DOUBLE_BUFFER 0
#define PROFILE 0
#include "tiled.inc"

#define KERNEL tiled_v5
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 1
#define DOUBLE_BUFFER 1
#define PROFILE 0
#include "tiled.inc"

#define KERNEL no_tiling
#define TILING 0
#define PADDED 1
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 1
#define DOUBLE_BUFFER 1
#define PROFILE 0
#include "tiled.inc"

#define KERNEL no_padding
#define TILING 1
#define PADDED 0
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 1
#define DOUBLE_BUFFER 1
#define PROFILE 0
#include "tiled.inc"

#define KERNEL no_simd_pragma
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 0
#define PRIVATE_OFFSETS 1
#define DOUBLE_BUFFER 1
#define PROFILE 0
#include "tiled.inc"

#define KERNEL no_private_offsets
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 0
#define DOUBLE_BUFFER 1
#define PROFILE 0
#include "tiled.inc"

#define KERNEL scan_profile
#define TILING 1
#define PADDED 1
#define EXPLICIT_SIMD 1
#define PRIVATE_OFFSETS 1
#define DOUBLE_BUFFER 1
#define PROFILE 1
#include "tiled.inc"

const scan_algo ABLATIONS[] = {
    {"v0", scan_blocked, 1}, {"v1", tiled_v1, 1}, {"v2", tiled_v2, 1},
    {"v3", tiled_v3, 1}, {"v4", tiled_v4, 1}, {"v5", tiled_v5, 1},
    {"no_tiling", no_tiling, 1}, {"no_padding", no_padding, 1},
    {"no_simd_pragma", no_simd_pragma, 1}, {"no_private_offsets", no_private_offsets, 1},
    {"no_double_buffer", tiled_v4, 1},
};
const size_t ABLATION_COUNT = sizeof(ABLATIONS) / sizeof(ABLATIONS[0]);

uint64_t mix64(uint64_t value)
{
    value = (value ^ (value >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    value = (value ^ (value >> 27)) * UINT64_C(0x94d049bb133111eb);
    return value ^ (value >> 31);
}

size_t compact_input(elem_t *in, size_t n, unsigned percent, uint64_t seed)
{
    const size_t target = n * percent / 100;
    size_t remaining = target;
    for (size_t i = 0; i < n; ++i) {
        const int keep = mix64(seed + i) % (n - i) < remaining;
        const elem_t label = (elem_t)i + 1;
        in[i] = keep ? 3 * label : -label;
        remaining -= (size_t)keep;
    }
    return target;
}
