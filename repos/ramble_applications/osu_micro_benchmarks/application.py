# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

import sys

from ramble.app.builtin.osu_micro_benchmarks import (
    OsuMicroBenchmarks as OsuMicroBenchmarksBase,
)
from ramble.appkit import *


class OsuMicroBenchmarks(OsuMicroBenchmarksBase):

    tags('synthetic','ats-6',
         'large-scale','multi-node','single-node',
         'atomics','managed-memory',
         'mpi','openshmem','upc','upc++','nccl','rccl',
         'network-bandwidth-bound','network-bisection-bandwidth-bound',
         'network-collectives','network-latency-bound',
         'network-multi-threaded','network-nonblocking-collectives',
         'network-onesided','network-point-to-point',
         'c','java','python','openacc')

    # Built by Spack's osu-micro-benchmarks but not listed by Ramble's
    # application: the persistent point-to-point benchmarks, and the
    # NCCL/RCCL ("xccl") ones, which are built with +cuda/+rocm and run
    # with -d cuda/rocm. Proposed to Ramble in
    # Ramble-Project/ramble#2019; only the ones Ramble does not define yet
    # are added, so this becomes a no-op once Ramble has them.
    added_two_rank_workloads = [
        "osu_latency_persistent",
        "osu_bw_persistent",
        "osu_bibw_persistent",
        "osu_xccl_latency",
        "osu_xccl_bw",
        "osu_xccl_bibw",
    ]
    added_workloads = added_two_rank_workloads + [
        "osu_xccl_allgather",
        "osu_xccl_allreduce",
        "osu_xccl_alltoall",
        "osu_xccl_bcast",
        "osu_xccl_reduce",
        "osu_xccl_reduce_scatter",
    ]

    added_two_rank_workloads = [
        w
        for w in added_two_rank_workloads
        if w not in OsuMicroBenchmarksBase.all_workloads
    ]
    added_workloads = [
        w for w in added_workloads if w not in OsuMicroBenchmarksBase.all_workloads
    ]

    for benchmark in added_workloads:
        executable(
            name=f"execute-{benchmark}",
            template=f"{benchmark} " + "{additional_args}",
            use_mpi=True,
        )
        workload(benchmark, executable=f"execute-{benchmark}")

    if added_workloads:
        workload_variable(
            "additional_args",
            default="-z",
            description="Additional arguments for benchmark",
            workloads=added_workloads,
        )

    for two_rank_workload in added_two_rank_workloads:
        with when(f"workload={two_rank_workload}"):
            register_validator(
                name="two-rank-workloads",
                predicate="{n_ranks} == 2",
                message="This workload requires 2 ranks.",
                fail_on_invalid=True,
            )

    all_workloads = OsuMicroBenchmarksBase.all_workloads + added_workloads
