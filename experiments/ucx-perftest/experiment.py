# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from benchpark.directives import maintainers, variant
from benchpark.experiment import Experiment
from benchpark.programming_model import ProgrammingModel, ProgrammingModelType


class UcxPerftest(
    Experiment,
    ProgrammingModel(
        ProgrammingModelType.Mpionly,
        ProgrammingModelType.Cuda,
    ),
):
    variant(
        "workload",
        default="tag_lat",
        values=(
            # UCP
            "tag_lat",
            "tag_bw",
            "tag_sync_lat",
            "tag_sync_bw",
            "ucp_put_lat",
            "ucp_put_bw",
            "ucp_get",
            "ucp_add",
            "ucp_fadd",
            "ucp_swap",
            "ucp_cswap",
            "ucp_am_lat",
            "ucp_am_bw",
            "stream_lat",
            "stream_bw",
            # UCT: these need additional_args="-d <device> -x <transport>"
            "am_lat",
            "am_bw",
            "put_lat",
            "put_bw",
            "get",
            "add_lat",
            "add_mr",
            "fadd",
            "swap",
            "cswap",
        ),
        multi=True,
        description="ucx_perftest test to run (-t)",
    )

    variant(
        "version",
        default="latest",
        values=("latest", "master", "1.22.0", "1.21.0", "1.20.0", "1.19.0"),
        description="UCX version",
    )

    variant(
        "ucx_features",
        default="none",
        values=("none", "verbs", "rc", "ud", "dc", "mlx5_dv", "ib_hw_tm", "rdmacm"),
        multi=True,
        description="variants of the ucx package to enable",
    )

    # Declared here, and not left as overrides of the Ramble variables, because
    # an override is split at its commas ("-m cuda,host", "UCX_TLS=rc,self").
    variant(
        "additional_args",
        default=" ",
        multi=True,
        description="further ucx_perftest options, given to both sides",
    )
    variant(
        "ucx_env",
        default=" ",
        multi=True,
        description="UCX settings for both sides, e.g. 'UCX_TLS=rc,self UCX_NET_DEVICES=mlx5_0:1'",
    )

    maintainers("yoshifuminakamura")

    def compute_applications_section(self):
        # The server and the client, on a node each
        self.add_experiment_variable("n_nodes", 2, True)
        self.add_experiment_variable("n_ranks", 2, True)
        n_resources = "{n_ranks}"

        if self.spec.satisfies("+cuda"):
            self.add_experiment_variable("n_gpus", 2, True)
            self.add_experiment_variable("mem_type", "cuda", False)
            n_resources = "{n_gpus}"

        for name in ("additional_args", "ucx_env"):
            value = ",".join(self.spec.variants[name]).strip()
            self.add_experiment_variable(name, value, False)

        self.add_experiment_variable("iterations", 100000, False)
        if self.spec.satisfies("exec_mode=test"):
            self.add_experiment_variable("msg_size", 8, True)
        else:  # exec_mode=perf
            self.add_experiment_variable("msg_size", [8, 8192, 1048576], True)

        self.set_required_variables(
            n_resources=n_resources, process_problem_size="", total_problem_size=""
        )

    def compute_package_section(self):
        features = "".join(
            f"+{feature}"
            for feature in self.spec.variants["ucx_features"]
            if feature != "none"
        )
        self.add_package_spec(self.name, [f"ucx{self.determine_version()}{features}"])
