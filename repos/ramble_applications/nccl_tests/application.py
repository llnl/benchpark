# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from ramble.app.builtin.nccl_tests import NcclTests as NcclTestsBase
from ramble.appkit import *


class NcclTests(NcclTestsBase):
    """Ramble's nccl-tests, plus the tests nccl-tests builds that it does not
    list (the same set rccl-tests has here).

    Ramble-Project/ramble#2018 adds them to Ramble. Only the ones Ramble does
    not define yet are added here, so this becomes a no-op once it has them.
    """

    added_tests = {
        name: binary
        for name, binary in {
            "broadcast": "broadcast_perf",
            "gather": "gather_perf",
            "hypercube": "hypercube_perf",
            "reduce": "reduce_perf",
            "scatter": "scatter_perf",
        }.items()
        if name not in NcclTestsBase.all_workloads
    }
    added_workloads = list(added_tests.keys())

    for workload_name, binary in added_tests.items():
        executable(
            f"{workload_name}-execute",
            template=[f"{binary} {{additional_args}}"],
            use_mpi=True,
        )
        workload(workload_name, executables=[f"{workload_name}-execute"])

    # The base application declares these for its own workloads only.
    for var_name, default, description, extra in (
        ("num_gpus_per_task", "1", "Number of GPUs per task", {}),
        ("begin_message_size", "8", "Beginning message size", {}),
        ("end_message_size", "8G", "Ending message size", {}),
        ("message_size_factor", "2", "Factor used in size sweep", {}),
        ("warmup_iters", "5", "Number of warmup iterations", {}),
        ("num_iters", "100", "Number of iterations to perform", {}),
        ("result_check", "1", "0 to skip checking, 1 to enable checking", {}),
        (
            "additional_args",
            "-b {begin_message_size} -e {end_message_size} -f {message_size_factor} "
            "-g {num_gpus_per_task} -w {warmup_iters} --iters {num_iters} -c {result_check}",
            "Arguments for the benchmark",
            {},
        ),
        (
            "nccl_tests_split_mask",
            "",
            'How NCCL communicators should be split, if at all. "0x7" for rail-aligned, '
            '"0x0" for world-level.',
            {"environment_variable_name": "NCCL_TESTS_SPLIT_MASK", "expandable": False},
        ),
    ):
        if not added_workloads:
            break
        workload_variable(
            var_name,
            default=default,
            description=description,
            workloads=added_workloads,
            **extra,
        )

    all_workloads = NcclTestsBase.all_workloads + added_workloads
