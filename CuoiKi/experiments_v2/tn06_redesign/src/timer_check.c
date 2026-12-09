#include <math.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

/* Each delta uses one clock on one thread. No synchronization inside the batch. */
int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    const int p = atoi(argv[1]);
    if (p != 4 && p != 16) return 2;
    double delta[16][3][4096];
    int observed = 0;
    #pragma omp parallel num_threads(p)
    {
        const int t = omp_get_thread_num();
        if (t == 0) observed = omp_get_num_threads();
        for (int b = 0; b < 3; ++b)
            for (int i = 0; i < 4096; ++i) {
                const double start = omp_get_wtime();
                delta[t][b][i] = omp_get_wtime() - start;
            }
    }
    if (observed != p) return 3;
    printf("TICK,%.17g\n", omp_get_wtick());
    for (int t = 0; t < p; ++t)
        for (int b = 0; b < 3; ++b)
            for (int i = 0; i < 4096; ++i) {
                if (!isfinite(delta[t][b][i]) || delta[t][b][i] < 0.0) return 4;
                printf("%d,%d,%d,%.17g\n", t, b, i, delta[t][b][i]);
            }
    return 0;
}
