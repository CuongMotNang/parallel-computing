#define _GNU_SOURCE
#include <errno.h>
#include <linux/perf_event.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static void probe(const char *name, unsigned type, unsigned long long event)
{
    struct perf_event_attr attr = {
        .type = type, .size = sizeof(attr), .config = event,
        .disabled = 1, .exclude_kernel = 1, .exclude_hv = 1,
    };
    const long fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
    if (fd < 0)
        printf("%s: unavailable (errno=%d, %s)\n", name, errno, strerror(errno));
    else {
        printf("%s: opened (availability probe only)\n", name);
        close((int)fd);
    }
}

int main(void)
{
    probe("software task-clock", PERF_TYPE_SOFTWARE, PERF_COUNT_SW_TASK_CLOCK);
    probe("hardware cycles", PERF_TYPE_HARDWARE, PERF_COUNT_HW_CPU_CYCLES);
    probe("hardware instructions", PERF_TYPE_HARDWARE, PERF_COUNT_HW_INSTRUCTIONS);
    probe("hardware cache-misses", PERF_TYPE_HARDWARE, PERF_COUNT_HW_CACHE_MISSES);
}
