CC = gcc
OPT ?= -O3 -march=native -std=gnu11 -fopenmp
WARN = -Wall -Wextra -Wpedantic
BUILD ?= build
COMMON = ../src/scan.c src/kernels.c src/compaction.c src/team.c
HEADERS = ../src/scan.h ../src/compact.c src/kernels.h src/tiled.inc src/team.h
FLAGS = $(OPT) $(WARN) -D_GNU_SOURCE -I../src -Isrc
WRAP = -Wl,--wrap=GOMP_parallel

.PHONY: all evidence sanitizer
all: $(BUILD)/bench $(BUILD)/test_extended $(BUILD)/test_legacy $(BUILD)/pmu_probe

$(BUILD):
	mkdir -p "$@"

$(BUILD)/bench: src/bench.c $(COMMON) $(HEADERS) | $(BUILD)
	$(CC) $(FLAGS) src/bench.c $(COMMON) $(WRAP) -o "$@"

$(BUILD)/test_extended: tests/correctness.c $(COMMON) $(HEADERS) | $(BUILD)
	$(CC) $(FLAGS) tests/correctness.c $(COMMON) $(WRAP) -o "$@"

$(BUILD)/test_legacy: ../src/test_scan.c ../src/scan.c ../src/scan.h | $(BUILD)
	$(CC) $(OPT) $(WARN) ../src/test_scan.c ../src/scan.c -o "$@"

$(BUILD)/pmu_probe: src/pmu_probe.c | $(BUILD)
	$(CC) -O2 -std=gnu11 $(WARN) "$<" -o "$@"

evidence: | $(BUILD)
	$(CC) $(FLAGS) -fopt-info-vec-all="$(BUILD)/vectorization.log" -S -fverbose-asm src/kernels.c -o "$(BUILD)/kernels.s"
	$(CC) $(FLAGS) -S -fverbose-asm ../src/scan.c -o "$(BUILD)/original-scan.s"

sanitizer:
	$(MAKE) BUILD="$(BUILD)/sanitized" OPT="-O1 -g -std=gnu11 -fopenmp -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all" all
