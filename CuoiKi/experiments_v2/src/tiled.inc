/* Each inclusion specializes one implementation at compile time. */
#if PROFILE
void KERNEL(const elem_t *in, elem_t *out, size_t n, scan_ws *ws,
            thread_phases phases[EXP_MAX_THREADS])
#else
static void KERNEL(const elem_t *in, elem_t *out, size_t n, scan_ws *ws)
#endif
{
    if (!n) return;
#if PADDED
    typedef struct {
        elem_t value;
        unsigned char pad[CACHE_LINE - sizeof(elem_t)];
    } slot;
    _Static_assert(sizeof(slot) == CACHE_LINE, "Unexpected scratch stride");
#else
    typedef struct { elem_t value; } slot;
#endif
    _Alignas(CACHE_LINE) slot parts[DOUBLE_BUFFER ? 2 : 1][EXP_MAX_THREADS];
#if !PRIVATE_OFFSETS
    elem_t offsets[EXP_MAX_THREADS + 1];
    elem_t shared_carry = 0;
#endif
#if !TILING
    (void)ws;
#endif
    #pragma omp parallel
    {
        const int p = omp_get_num_threads(), t = omp_get_thread_num();
#if TILING
        const size_t block = ws->block;
#else
        const size_t block = (n + (size_t)p - 1) / (size_t)p;
#endif
        const size_t tile = block * (size_t)p;
        unsigned buffer = 0;
#if PRIVATE_OFFSETS
        elem_t carry = 0;
#endif
#if PROFILE
        thread_phases timing = {0};
        const double thread_start = omp_get_wtime();
#endif
        for (size_t base = 0; base < n; base += tile) {
#if PROFILE
            const double reduce_start = omp_get_wtime();
#endif
            const size_t start = base + (size_t)t * block;
            const size_t lo = start < n ? start : n;
            const size_t hi = block < n - lo ? lo + block : n;
            elem_t sum = 0;
#if EXPLICIT_SIMD
            #pragma omp simd reduction(+:sum)
#endif
            for (size_t i = lo; i < hi; ++i) sum += in[i];
            parts[buffer][t].value = sum;
#if PROFILE
            const double arrive = omp_get_wtime();
#endif
            #pragma omp barrier
#if PROFILE
            const double leave = omp_get_wtime();
            timing.reduce += arrive - reduce_start;
            timing.barrier += leave - arrive;
#endif
#if PRIVATE_OFFSETS
            elem_t offset = carry, total = 0;
            for (int j = 0; j < p; ++j) {
                const elem_t value = parts[buffer][j].value;
                if (j < t) offset += value;
                total += value;
            }
            carry += total;
#else
            #pragma omp single
            {
                offsets[0] = shared_carry;
                for (int j = 0; j < p; ++j)
                    offsets[j + 1] = offsets[j] + parts[buffer][j].value;
                shared_carry = offsets[p];
            }
            const elem_t offset = offsets[t];
#endif
#if PROFILE
            const double scan_start = omp_get_wtime();
            timing.offset += scan_start - leave;
#endif
            sum = offset;
            for (size_t i = lo; i < hi; ++i) {
                sum += in[i];
                out[i] = sum;
            }
#if PROFILE
            timing.scan += omp_get_wtime() - scan_start;
#endif
#if DOUBLE_BUFFER
            buffer ^= 1;
#elif PRIVATE_OFFSETS
            /* Readers must finish before this buffer is written again. */
            #pragma omp barrier
#endif
        }
#if PROFILE
        timing.elapsed = omp_get_wtime() - thread_start;
        phases[t] = timing;
#endif
    }
}
#undef KERNEL
#undef TILING
#undef PADDED
#undef EXPLICIT_SIMD
#undef PRIVATE_OFFSETS
#undef DOUBLE_BUFFER
#undef PROFILE
