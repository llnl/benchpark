# Copyright 2024 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

import math

from benchpark.caliper import Caliper
from benchpark.directives import maintainers, variant
from benchpark.experiment import Experiment
from benchpark.programming_model import ProgrammingModel, ProgrammingModelType
from benchpark.scaling import Scaling, ScalingMode


class PyScaffold(
    Experiment,
    ProgrammingModel(ProgrammingModelType.Cuda, ProgrammingModelType.Rocm),
    Scaling(ScalingMode.Strong, ScalingMode.Weak),
    Caliper,
):
    maintainers("michaelmckinsey1")

    variant(
        "workload",
        default="sweep",
        values=("sweep",),
    )

    variant("version", default="main", values=("main",), description="app version")

    def compute_applications_section(self):

        n_gpus = 1
        config_url = "https://raw.githubusercontent.com/LBANN/ScaFFold/refs/heads/main/ScaFFold/configs/benchmark_default.yml"
        batch_size = 1
        sharding = [1, 1, 1]
        shards = math.prod(sharding)

        if self.spec.satisfies("exec_mode=test"):
            epochs = 10
            problem_scale = 7
        else:
            epochs = -1
            problem_scale = 8
            n_gpus = 4

        if self.spec.satisfies("+strong"):
            batch_size = "{n_gpus} * {scaling_factor}**{scaling_iterations}"

        self.add_experiment_variable("n_gpus", n_gpus, True)
        self.add_experiment_variable("problem_scale", problem_scale, True)
        self.add_experiment_variable("num_epochs", epochs, True)
        self.add_experiment_variable("local_batch_size", batch_size, True)
        self.add_experiment_variable(
            "sharding", " ".join(str(shard) for shard in sharding), False
        )
        self.add_experiment_variable("shards", shards, False)

        self.add_experiment_variable("config_url", config_url, False)

        self.register_scaling_config(
            {
                ScalingMode.Strong: {
                    "n_gpus": lambda var, itr, dim, scaling_factor: (
                        var.val(dim) * scaling_factor
                    ),
                    "batch_size": lambda var, itr, dim, scaling_factor: (
                        var.val(dim) / scaling_factor
                    ),
                },
                ScalingMode.Weak: {
                    "n_gpus": lambda var, itr, dim, scaling_factor: (
                        var.val(dim) * scaling_factor
                    ),
                    "batch_size": lambda var, itr, dim, scaling_factor: var.val(dim),
                },
            }
        )

        self.set_required_variables(
            n_resources="{n_gpus}",
            process_problem_size="{batch_size}/{shards}",
            total_problem_size="{batch_size}*{n_gpus}/{shards}",
        )

    def compute_package_section(self):
        if self.spec.variants["package_manager"][0] != "spack-pip":
            raise ValueError(
                "Use the 'spack-pip' package manager for this benchmark. Set 'package_manager=spack-pip'"
            )
        elif self.spec.variants["allocation"][0] != "torchrun-hpc":
            raise ValueError(
                "Use the 'torchrun-hpc' launcher mode for this benchmark. Set 'allocation=torchrun-hpc'"
            )

        # ScaFFold no longer provides cuda or rocm extras. Select PyTorch
        # explicitly and keep the shared dependencies in ScaFFold's metadata.
        scaffold_req = "ScaFFold @ git+https://github.com/LBANN/ScaFFold.git"
        pip_options = []
        extra_reqs = [
            "distconv @ git+https://github.com/LBANN/DistConv.git@084b20a",
        ]
        if self.spec.satisfies("+rocm"):
            scaffold_req = "ScaFFold[torch] @ git+https://github.com/LBANN/ScaFFold.git"
            pip_options.extend(
                [
                    "--extra-index-url https://download.pytorch.org/whl/rocm7.14",
                    "--find-links https://download.pytorch.org/whl/triton-rocm/",
                ]
            )
            extra_reqs.extend(["triton-rocm", "torch==2.15.0+rocm7.14"])
            # Allow the site-specific MPICH build if it is available.
            # ScaFFold requires mpi4py==4.1.2 in its base dependencies.
        elif self.spec.satisfies("+cuda"):
            pip_options.append(
                "--extra-index-url https://download.pytorch.org/whl/cu132"
            )
            extra_reqs.extend(
                [
                    "torch==2.15.0+cu132",
                    # Prevent using the WCI +mpich build on CUDA systems.
                    "mpi4py===4.1.2",
                ]
            )
        self.add_package_spec(
            self.name,
            [f"py-scaffold@{self.spec.variants['version'][0]}"],
            package_manager="spack",
        )
        self.add_package_spec(
            self.name,
            ["\n".join(pip_options + [scaffold_req] + extra_reqs)],
            package_manager="pip",
        )
