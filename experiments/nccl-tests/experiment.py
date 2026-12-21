# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from benchpark.directives import maintainers, variant
from benchpark.experiment import Experiment
from benchpark.programming_model import ProgrammingModel, ProgrammingModelType


class NcclTests(
    Experiment,
    ProgrammingModel(
        ProgrammingModelType.Cuda,
    ),
):
    """NCCL Tests (https://github.com/NVIDIA/nccl-tests), shaped like
    rccl-tests: one MPI rank per GPU, and NCCL does the communication.
    """

    two_rank_workloads = ("send-recv",)

    variant(
        "workload",
        default="all-reduce",
        values=(
            "all-gather",
            "all-reduce",
            "all-to-all",
            "broadcast",
            "gather",
            "hypercube",
            "reduce",
            "reduce-scatter",
            "scatter",
            "send-recv",
        ),
        multi=True,
        description="nccl-tests collectives to run",
    )

    variant(
        "version",
        default="2.17.6",
        values=("latest", "2.17.6", "2.16.3"),
        description="app version",
    )

    maintainers("yoshifuminakamura")

    def compute_applications_section(self):
        if self.spec.satisfies("exec_mode=test"):
            self.add_experiment_variable("n_nodes", 1, True)
            self.add_experiment_variable("end_message_size", "128M", False)
            self.add_experiment_variable("num_iters", 20, False)
        else:  # exec_mode=perf: cross the network
            self.add_experiment_variable("n_nodes", 2, True)
            self.add_experiment_variable("end_message_size", "8G", False)
            self.add_experiment_variable("num_iters", 100, False)

        if any(
            self.spec.satisfies(f"workload={workload}")
            for workload in self.two_rank_workloads
        ):
            self.add_experiment_variable("n_gpus", 2, True)
        else:
            self.add_experiment_variable(
                "n_gpus", "{n_nodes}*{sys_gpus_per_node}", True
            )
        self.add_experiment_variable("num_gpus_per_task", 1, False)

        # Each test sweeps message sizes, so there is no single problem size
        self.set_required_variables(
            n_resources="{n_gpus}", process_problem_size="", total_problem_size=""
        )

    def compute_package_section(self):
        self.add_package_spec(self.name, [f"nccl-tests{self.determine_version()} +mpi"])
