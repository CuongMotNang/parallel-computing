/* Reuse the original file-local kernels and predicate in this translation unit. */
#define main legacy_compaction_cli
#include "../../src/compact.c"
#undef main
#include "kernels.h"

static size_t seq(const elem_t *in, elem_t *out, size_t n,
                  elem_t *flag, elem_t *pos, scan_ws *ws)
{
    (void)flag;
    (void)pos;
    (void)ws;
    return compact_seq(in, out, n);
}

static size_t fused(const elem_t *in, elem_t *out, size_t n,
                    elem_t *flag, elem_t *pos, scan_ws *ws)
{
    (void)flag;
    (void)pos;
    return compact_fused(in, out, n, ws->block);
}

const char *const COMPACT_NAMES[] = {"seq", "par3", "fused"};
const compact_fn COMPACT_KERNELS[] = {seq, compact_par3, fused};
