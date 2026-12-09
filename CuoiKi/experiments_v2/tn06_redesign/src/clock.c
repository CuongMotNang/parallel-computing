#include "profile.h"

/* A separate translation unit and no LTO keep both clock targets outside the worker. */
double sham_clock(void)
{
    return 1.0;
}
