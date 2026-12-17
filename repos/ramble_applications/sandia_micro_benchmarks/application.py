# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

import sys

from ramble.appkit import *


class SandiaMicroBenchmarks(ExecutableApplication):
    """Sandia Micro Benchmarks

    Message rate benchmarks for MPI communication patterns:
    - mpi_overhead: 2-rank overhead measurement
    - msgrate_9pt: 9-point stencil (8 peers) using pre-post pattern
    - msgrate_27pt: 27-point stencil (26 peers) using pre-post pattern
    - rma_mt: RMA multi-threaded test
    """
    name = "Sandia Micro Benchmarks"

    # Tags for benchmark categorization
    tags = ("mpi", "communication", "microbenchmark")

    # MPI overhead benchmark (2 ranks)
    executable('mpi_overhead_exe', 'mpi_overhead', use_mpi=True)

    # msgrate for 9-point stencil (8 peers)
    # -t {test_pattern}: specify which test pattern to run (optional, omit to run all)
    #    Options: 'pre-post', 'all-start', 'single-direction', 'pair-based'
    # -i iterations: number of iterations
    # -m message_batches: number of message batches
    # -c cache_size: cache-clear buffer per rank
    # -B memory_budget: benchmark-controlled memory budget per node
    # NOTE: Removed -o flag for human-readable output with labels (cleaner FOM parsing)
    #
    # To run ONLY pre-post pattern: set test_pattern='pre-post' in experiment variables
    # To run all patterns: set test_pattern='' (empty string) or omit the variable
    executable(
        'msgrate_9pt_exe',
        'msgrate -n {ppn} -p {peers} {test_pattern_flag} -i {iterations} -m {message_batches} -s {message_size} -c {cache_size} -B {memory_budget}',
        use_mpi=True
    )

    # msgrate for 27-point stencil (26 peers)
    executable(
        'msgrate_27pt_exe',
        'msgrate -n {ppn} -p {peers} {test_pattern_flag} -i {iterations} -m {message_batches} -s {message_size} -c {cache_size} -B {memory_budget}',
        use_mpi=True
    )

    # RMA multi-threaded test
    executable(
        'rma_mt_exe',
        'msgrate -n {ppn} -p {peers} {test_pattern_flag} -i {iterations} -m {message_batches} -s {message_size} -c {cache_size} -B {memory_budget}',
        use_mpi=True
    )

    # Workload definitions
    workload('mpi_overhead', executables=['mpi_overhead_exe'])
    workload('msgrate_9pt', executables=['msgrate_9pt_exe'])
    workload('msgrate_27pt', executables=['msgrate_27pt_exe'])
    workload('rma_mt', executables=['rma_mt_exe'])

    # Register validators for minimum rank requirements
    # mpi_overhead requires exactly 2 ranks
    with when('workload=mpi_overhead'):
        register_validator(
            name='two-rank-workload',
            predicate='{n_ranks} == 2',
            message='mpi_overhead workload requires exactly 2 ranks.',
            fail_on_invalid=True,
        )

    # msgrate_9pt requires minimum 9 ranks (8 peers + self)
    # Ranks must be in multiples of 9 for proper stencil alignment
    with when('workload=msgrate_9pt'):
        register_validator(
            name='nine-rank-minimum',
            predicate='{n_ranks} >= 9',
            message='msgrate_9pt workload requires at least 9 ranks (8 peers + 1).',
            fail_on_invalid=True,
        )
        register_validator(
            name='stencil-multiple',
            predicate='{n_ranks} % 9 == 0',
            message='msgrate_9pt workload requires n_ranks to be a multiple of 9 for proper stencil alignment.',
            fail_on_invalid=True,
        )

    # msgrate_27pt requires minimum 27 ranks (26 peers + self)
    # Ranks must be in multiples of 27 for proper stencil alignment
    with when('workload=msgrate_27pt'):
        register_validator(
            name='twentyseven-rank-minimum',
            predicate='{n_ranks} >= 27',
            message='msgrate_27pt workload requires at least 27 ranks (26 peers + 1).',
            fail_on_invalid=True,
        )
        register_validator(
            name='stencil-multiple',
            predicate='{n_ranks} % 27 == 0',
            message='msgrate_27pt workload requires n_ranks to be a multiple of 27 for proper stencil alignment.',
            fail_on_invalid=True,
        )

    # rma_mt uses 9-point stencil pattern (8 peers)
    with when('workload=rma_mt'):
        register_validator(
            name='nine-rank-minimum',
            predicate='{n_ranks} >= 9',
            message='rma_mt workload requires at least 9 ranks (8 peers + 1).',
            fail_on_invalid=True,
        )
        register_validator(
            name='stencil-multiple',
            predicate='{n_ranks} % 9 == 0',
            message='rma_mt workload requires n_ranks to be a multiple of 9 for proper stencil alignment.',
            fail_on_invalid=True,
        )

    # Workload variables
    workload_variable(
        'ppn',
        default='1',
        description='Number of MPI processes per node',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'peers',
        default='8',
        description='Number of communication peers (8 for 9-pt, 26 for 27-pt stencil)',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'test_pattern',
        default='pre-post',
        description='Test pattern to run: pre-post, all-start, single-direction, pair-based, or empty for all',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'test_pattern_flag',
        default='-t {test_pattern}',
        description='Flag for test pattern (computed from test_pattern)',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'iterations',
        default='100',
        description='Number of iterations',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'message_batches',
        default='64',
        description='Number of message batches',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'message_size',
        default='1024',
        description='Message size in bytes',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'cache_size',
        default='67108864',  # 64 MiB cache-clear buffer per rank
        description='Cache size in bytes for cache clearing (per rank)',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    workload_variable(
        'memory_budget',
        default='8589934592',  # 8 GiB benchmark memory budget per node
        description='Benchmark-controlled memory budget per node in bytes',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    # Figures of merit for mpi_overhead workload
    figure_of_merit(
        'overhead',
        log_file='{experiment_run_dir}/{experiment_name}.out',
        fom_regex=r'(?:[0-9]+\.?[0-9]* +){4}(?P<fom>[0-9]+\.[0-9]*)',
        group_name='fom',
        units='%',
        workloads=['mpi_overhead']
    )

    # Figures of merit for msgrate workloads
    # Machine-readable output format (with -o or without labels):
    # Format: <ranks> <peers> <iters> <warmup> <size> <cache> <mode> <single> <pair> <pre-post> <all-start>
    # With -t flag (single test): <ranks> <peers> <iters> <warmup> <size> <cache> <mode> <value>
    #
    # We'll extract the last value on the line as pre_post (most common case with -t pre-post)
    # For all patterns, the last 4 values are: single_dir pair_based pre_post all_start

    figure_of_merit(
        'msgrate_single_direction',
        log_file='{experiment_run_dir}/{experiment_name}.out',
        fom_regex=r'^\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+(?P<single_dir>[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?)\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s*$',
        group_name='single_dir',
        units='msgs/sec',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    figure_of_merit(
        'msgrate_pair_based',
        log_file='{experiment_run_dir}/{experiment_name}.out',
        fom_regex=r'^\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+(?P<pair_based>[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?)\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s*$',
        group_name='pair_based',
        units='msgs/sec',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    figure_of_merit(
        'msgrate_pre_post',
        log_file='{experiment_run_dir}/{experiment_name}.out',
        fom_regex=r'^\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+(?:[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+)?(?P<pre_post>[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?)(?:\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?)?\s*$',
        group_name='pre_post',
        units='msgs/sec',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    figure_of_merit(
        'msgrate_all_start',
        log_file='{experiment_run_dir}/{experiment_name}.out',
        fom_regex=r'^\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?\s+(?P<all_start>[0-9]+\.?[0-9]*(?:[eE][+-]?[0-9]+)?)\s*$',
        group_name='all_start',
        units='msgs/sec',
        workloads=['msgrate_9pt', 'msgrate_27pt', 'rma_mt']
    )

    # Success criteria: ensure the benchmark completed (machine-readable output)
    # Matches the numeric output line
    success_criteria(
        'completed',
        mode='string',
        match=r'^\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+[0-9]+\.[0-9]',
        file='{experiment_run_dir}/{experiment_name}.out'
    )
