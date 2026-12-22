# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from benchpark.base_paths import base_paths
from benchpark.directives import maintainers, variant
from benchpark.experiment import Experiment
from benchpark.programming_model import ProgrammingModel, ProgrammingModelType
from benchpark.scaling import Scaling, ScalingMode


class Lammps(
    Experiment,
    ProgrammingModel(
        ProgrammingModelType.Mpionly,
        ProgrammingModelType.Openmp,
        ProgrammingModelType.Cuda,
        ProgrammingModelType.Rocm,
    ),
    Scaling(ScalingMode.Weak),
):
    variant(
        "workload",
        default="pace",
        values=("pace",),
        description="workloads",
    )

    variant(
        "version",
        default="20260930.1",
        values=("develop", "20260930.2", "20260930.1", "latest"),
        description="app version",
    )

    # Concretization uses the first condition when the model is still unset.
    # Keep the non-ROCm condition first so explicit MPI settings do not enable ROCm.
    variant(
        "gpu-aware-mpi",
        default=False,
        values=(True, False),
        description="Use GPU-aware MPI",
        when="~rocm",
    )

    variant(
        "gpu-aware-mpi",
        default=True,
        values=(True, False),
        description="Enable GPU-aware MPI",
        when="+rocm",
    )

    variant(
        "apu",
        default=False,
        values=(True, False),
        description="Enable APU support",
        when="+rocm",
    )

    variant(
        "kokkos-tools",
        default=False,
        values=(True, False),
        description="Enable Kokkos tools",
    )

    variant(
        "other",
        default=False,
        values=(True, False),
        description="Set other input/environment variables",
    )

    maintainers("simongdg", "rfhaque")

    def compute_applications_section(self):
        if self.spec.satisfies("exec_mode=test"):
            if self.spec.satisfies("workload=pace"):
                self.add_experiment_variable("Lprime", "4", True)
        else:
            if self.spec.satisfies("workload=pace"):
                self.add_experiment_variable("Lprime", "64", True)

        if self.spec.satisfies("workload=pace"):
            self.add_experiment_variable("nscale", "{n_nodes}", True)

        if self.spec.satisfies("+rocm") or self.spec.satisfies("+cuda"):
            kokkos_mode = "g 1"
            kokkos_gpu_aware = (
                "gpu/aware on"
                if self.spec.satisfies("+gpu-aware-mpi")
                else "gpu/aware off"
            )
            kokkos_comm = "comm device"
        else:
            kokkos_mode = "t {n_threads_per_proc}"
            kokkos_gpu_aware = "gpu/aware off"
            kokkos_comm = "comm host"

        self.add_experiment_variable("kokkos_mode", kokkos_mode, False)
        self.add_experiment_variable("kokkos_gpu_aware", kokkos_gpu_aware, False)
        self.add_experiment_variable("kokkos_comm", kokkos_comm, False)

        if self.spec.satisfies("exec_mode=test"):
            self.add_experiment_variable("n_resources", 4, False)
            if self.spec.satisfies("+weak"):
                self.register_scaling_config(
                    {
                        ScalingMode.Weak: {
                            "n_resources": lambda var, itr, dim, scaling_factor: (
                                var.val(dim) * scaling_factor
                            ),
                        },
                    }
                )
        else:
            if self.spec.satisfies("+weak"):
                self.register_scaling_config(
                    {
                        ScalingMode.Weak: {
                            "n_resources": None,
                        },
                    }
                )
                n_resources = [4, 8, 16, 32, 64, 128, 256, 512, 768, 1024, 1392]
            else:
                n_resources = 4
            self.add_experiment_variable("n_resources", n_resources, False)

        if self.spec.satisfies("+rocm"):
            if self.spec.satisfies("+other"):
                self.set_environment_variable("MPICH_OFI_NIC_POLICY", "GPU")
                self.set_environment_variable("FI_HMEM", "rocr")
                self.set_environment_variable("HUGETLB_MORECORE", "yes")
                self.set_environment_variable("HUGETLB_RESTRICT_EXE", "defrag:lmp")
                self.set_environment_variable("HSA_XNACK", 1)

        if self.spec.satisfies("+openmp"):
            self.add_experiment_variable("n_threads_per_proc", 1, True)

        if self.spec.satisfies("+cuda") or self.spec.satisfies("+rocm"):
            self.add_experiment_variable("n_gpus", "{n_resources}", True)
        else:
            self.add_experiment_variable("n_ranks", "{n_resources}", True)

        if self.spec.satisfies("workload=pace"):
            self.add_experiment_variable(
                "input_file",
                str(
                    base_paths.benchpark_root
                    / "experiments"
                    / "lammps"
                    / "data"
                    / "in.pace.fcr"
                ),
                False,
            )
            self.set_required_variables(
                process_problem_size="{Lprime}*{Lprime}*{Lprime}*4*nscale/{n_resources}",
                total_problem_size="{Lprime}*{Lprime}*{Lprime}*4*nscale",
            )

    def compute_package_section(self):
        apu = ""
        if self.spec.satisfies("+rocm"):
            if self.spec.satisfies("+apu"):
                apu = "+apu"

        pace = "+ml-pace" if self.spec.satisfies("workload=pace") else "~ml-pace"

        kokkos_tools = (
            "+kokkos-tools" if self.spec.satisfies("+kokkos-tools") else "~kokkos-tools"
        )

        self.add_package_spec(
            self.name,
            [
                f"lammps{self.determine_version()} +kokkos +mpi ~kspace lammps_sizes=bigbig +xpmem +hugetlbfs {pace} {apu} {kokkos_tools}"
            ],
        )
