# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

import os
import sys

from ramble.appkit import *


class SpartaSnl(ExecutableApplication):
    """Define SNL Sparta application"""

    name = "sparta-snl"

    maintainers("rfhaque")

    tags('asc','ats-6','chemistry','particles',
         'direct-solve','montecarlo','structured-grid',
         'large-scale','multi-node',
         'mpi','c++')

    executable(
        "copy",
        template=[
            'cp {input_dir}/* {experiment_run_dir}/',
            'mv {experiment_run_dir}/in.collide_halt_balance {experiment_run_dir}/in.collide_halt_balance.tmp',
        ],
        use_mpi=False,
    )
    executable(
        "execute-collide-halt-balance",
        f"spa_"
        + ' -sf kk -k on {kokkos_mode} -pk kokkos {kokkos_gpu_aware}'
        + ' -in in.collide_halt_balance.tmp'
        + ' -var nloc "{nloc}" -var nscale "{nscale}"',
        use_mpi=True,
    )

    workload(
        "collide_halt_balance",
        executables=["copy", "execute-collide-halt-balance"],
    )

    workload_variable(
        "input_dir",
        default="",
        description="Input directory; all input files must be in this directory",
        workloads=["collide_halt_balance"],
    )

    workload_variable(
        "nloc",
        default="",
        description="Size per rank input variable (must be supplied by the user)",
        workloads=["collide_halt_balance"],
    )

    workload_variable(
        "nscale",
        default="",
        description="nscale input variable (must be supplied by the user)",
        workloads=["collide_halt_balance"],
    )

    workload_variable(
        "kokkos_mode",
        default="",
        description="Kokkos GPU or OpenMP threads per rank",
        workloads=["collide_halt_balance"],
    )

    workload_variable(
        "kokkos_gpu_aware",
        default="gpu/aware no",
        description="Enable Kokkos GPU-aware MPI",
        workloads=["collide_halt_balance"],
    )
