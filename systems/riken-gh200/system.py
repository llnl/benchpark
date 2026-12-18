# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

import sys

from packaging.version import Version

from benchpark.cudasystem import CudaSystem
from benchpark.directives import maintainers, variant
from benchpark.openmpsystem import OpenMPCPUOnlySystem
from benchpark.paths import hardware_descriptions
from benchpark.system import (
    System,
    compiler_def,
    compiler_section_for,
    merge_dicts,
)


class RikenGh200(System):
    maintainers("jdomke", "SBA0486")

    id_to_resources = {
        "gh200": {
            "sys_cores_per_node": 72,
            "sys_gpus_per_node": 1,
            "sys_mem_per_node_GB": 512,
            "system_site": "rccs",
            "queue": "qc-gh200",
            "hardware_key": str(hardware_descriptions)
            + "/NVIDIA-neoverse-GH200-Infiniband/hardware_description.yaml",
        },
    }

    variant(
        "compiler",
        default="gcc",
        values=("gcc", "nvhpc", "cuda"),
        description="Which compiler to use",
    )
    variant(
        "gcc",
        default="13.3.0",
        values=("13.3.0", "14.3.0", "15.2.0"),
        description="GCC version",
    )
    variant(
        "cuda",
        default="13.4",
        values=("13.0", "13.2", "13.3", "13.4", "12.9", "12.6", "12.3"),
        description="CUDA version",
    )
    variant(
        "cuda12",
        default=False,
        values=(True, False),
        description="CUDA 12 series, ON/OFF",
    )
    variant(
        "nvhpc",
        default="26.9",
        values=("26.9", "26.5", "26.3", "25.9", "25.7", "25.1", "24.9", "24.3"),
        description="NVHPC version",
    )
    variant(
        "bank",
        default="none",
        description="Submit a job to a specific named bank",
    )

    def __init__(self, spec):
        super().__init__(spec)
        self.programming_models = [CudaSystem(), OpenMPCPUOnlySystem()]
        self.cuda_version = Version(self.spec.variants["cuda"][0])
        self.gcc_version = Version(self.spec.variants["gcc"][0])
        self.cuda_flag = self.spec.variants["cuda12"][0]
        self.nvhpc_version = Version(self.spec.variants["nvhpc"][0])
        pnt = sys.argv[1]
        nvhpc_cuda_version = {
            "26.9": "13.3",
            "26.5": "13.2",
            "26.3": "13.1",
            "25.9": "13.0",
            "25.7": "12.9",
            "25.1": "12.6",
            "24.9": "12.6",
            "24.3": "12.3",
        }
        if self.spec.satisfies("compiler=nvhpc"):
            self.cuda_version = nvhpc_cuda_version.get(
                str(self.nvhpc_version), self.cuda_version
            )
        else:
            if str(self.cuda_version).split(".")[0] == "12":
                if str(self.cuda_flag) == "False":
                    self.cuda_version = "13.0"
                    if str(pnt) == "system":
                        print(
                            "\n CUDA 12 series has been deleted by the administrator."
                        )
                        print(" Changing to cuda@13.0 and continuing the process.\n")
        self.scheduler = "slurm"

        attrs = self.id_to_resources.get("gh200")
        for k, v in attrs.items():
            setattr(self, k, v)

    def compute_packages_section(self):
        selections = {
            "packages": {
                "all": {
                    "providers": {
                        "mpi": ["openmpi"],
                        "blas": ["openblas"],
                        "lapack": ["openblas"],
                        "scalapack": ["netlib-scalapack"],
                        "fftw-api": ["fftw"],
                    },
                    "permissions": {"write": "group"},
                },
                # The qc-gh200 nodes run Ubuntu 24.04 since the 2026-10
                # maintenance (Rocky 9 before); the /usr externals below are
                # the Ubuntu packages found on them.
                "autoconf": {
                    "externals": [
                        {
                            "spec": "autoconf@2.71",
                            "prefix": "/usr",
                        }
                    ]
                },
                "automake": {
                    "externals": [
                        {
                            "spec": "automake@1.16.5",
                            "prefix": "/usr",
                        }
                    ]
                },
                "binutils": {
                    "externals": [
                        {
                            "spec": "binutils@2.42~gold~headers",
                            "prefix": "/usr",
                        }
                    ]
                },
                "bzip2": {
                    "externals": [
                        {
                            "spec": "bzip2@1.0.8",
                            "prefix": "/usr",
                        }
                    ]
                },
                "bison": {
                    "externals": [
                        {
                            "spec": "bison@3.8.2",
                            "prefix": "/usr",
                        }
                    ]
                },
                "cmake": {
                    "externals": [
                        {
                            "spec": "cmake@3.28.3",
                            "prefix": "/usr",
                        }
                    ]
                },
                "coreutils": {
                    "externals": [
                        {
                            "spec": "coreutils@9.4",
                            "prefix": "/usr",
                        }
                    ]
                },
                "curl": {
                    "externals": [
                        {
                            "spec": "curl@8.5.0+gssapi+ldap+nghttp2",
                            "prefix": "/usr",
                        }
                    ]
                },
                "diffutils": {
                    "externals": [
                        {
                            "spec": "diffutils@3.10",
                            "prefix": "/usr",
                        }
                    ]
                },
                "findutils": {
                    "externals": [
                        {
                            "spec": "findutils@4.9.0",
                            "prefix": "/usr",
                        }
                    ]
                },
                "flex": {
                    "externals": [
                        {
                            "spec": "flex@2.6.4+lex",
                            "prefix": "/usr",
                        }
                    ]
                },
                "gawk": {
                    "externals": [
                        {
                            "spec": "gawk@5.2.1",
                            "prefix": "/usr",
                        }
                    ]
                },
                "gettext": {
                    "externals": [
                        {
                            "spec": "gettext@0.21",
                            "prefix": "/usr",
                        }
                    ]
                },
                "git": {
                    "externals": [
                        {
                            "spec": "git@2.43.0~tcltk",
                            "prefix": "/usr",
                        }
                    ]
                },
                "gmake": {
                    "externals": [
                        {
                            "spec": "gmake@4.3",
                            "prefix": "/usr",
                        }
                    ]
                },
                "groff": {
                    "externals": [
                        {
                            "spec": "groff@1.23.0",
                            "prefix": "/usr",
                        }
                    ]
                },
                "libevent": {
                    "externals": [
                        {
                            "spec": "libevent@2.1.12",
                            "prefix": "/lvs0/rccs-nghpcadu/share/spack/opt/spack/neoverse_v2/libevent-2.1.12",
                        }
                    ]
                },
                "libiconv": {
                    "externals": [
                        {
                            "spec": "libiconv@1.18",
                            "prefix": "/lvs0/rccs-nghpcadu/share/spack/opt/spack/neoverse_v2/libiconv-1.18",
                        }
                    ]
                },
                "libtool": {
                    "externals": [
                        {
                            "spec": "libtool@2.4.7",
                            "prefix": "/lvs0/rccs-nghpcadu/share/spack/opt/spack/neoverse_v2/libtool-2.4.7",
                        }
                    ]
                },
                "m4": {
                    "externals": [
                        {
                            "spec": "m4@1.4.19",
                            "prefix": "/usr",
                        }
                    ]
                },
                "openssh": {
                    "externals": [
                        {
                            "spec": "openssh@9.6p1",
                            "prefix": "/usr",
                        }
                    ]
                },
                "openssl": {
                    "externals": [
                        {
                            "spec": "openssl@3.0.13",
                            "prefix": "/usr",
                        }
                    ]
                },
                "perl": {
                    "externals": [
                        {
                            "spec": "perl@5.38.2~cpanm+opcode+open+shared+threads",
                            "prefix": "/usr",
                        }
                    ]
                },
                "pkgconf": {
                    "externals": [
                        {
                            "spec": "pkgconf@1.8.1",
                            "prefix": "/usr",
                        }
                    ]
                },
                "python": {
                    "externals": [
                        {
                            "spec": "python@3.12.3",
                            "prefix": "/usr",
                        }
                    ]
                },
                "sed": {
                    "externals": [
                        {
                            "spec": "sed@4.9",
                            "prefix": "/usr",
                        }
                    ]
                },
                "slurm": {
                    "externals": [
                        {
                            "spec": "slurm@24.05.8",
                            "prefix": "/usr",
                        }
                    ]
                },
                "tar": {
                    "externals": [
                        {
                            "spec": "tar@1.35",
                            "prefix": "/usr",
                        }
                    ]
                },
                "xz": {
                    "externals": [
                        {
                            "spec": "xz@5.4.5",
                            "prefix": "/usr",
                        }
                    ]
                },
                "zlib": {
                    "externals": [
                        {
                            "spec": "zlib@1.3",
                            "prefix": "/usr",
                        }
                    ]
                },
                "zstd": {
                    "externals": [
                        {
                            "spec": "zstd@1.5.5",
                            "prefix": "/usr",
                        }
                    ]
                },
            }
        }
        if self.spec.satisfies("compiler=gcc") or self.spec.satisfies("compiler=cuda"):
            selections["packages"] |= {
                "openmpi": {
                    "externals": [
                        {
                            "spec": "openmpi@4.1.8",
                            "prefix": "/lvs0/rccs-nghpcadu/share/spack/opt/spack/neoverse_v2/openmpi-4.1.8",
                        },
                    ],
                },
            }
        else:
            ompi_version = "4.1.7a1"
            if str(self.nvhpc_version) == "25.9" or str(self.nvhpc_version) == "26.3":
                ompi_version = "4.1.9a1"
            if str(self.nvhpc_version) == "26.5" or str(self.nvhpc_version) == "26.9":
                ompi_version = "5.0.10rc2"
            selections["packages"] |= {
                "openmpi": {
                    "externals": [
                        {
                            "spec": f"openmpi@{ompi_version}+cuda cuda_arch=90",
                            "prefix": f"/opt/nvidia/hpc_sdk/Linux_aarch64/{self.nvhpc_version}/comm_libs/{self.cuda_version}/hpcx/latest/ompi",
                        },
                    ],
                    "buildable": False,
                },
                "mpi": {"buildable": False},
            }
        if not self.spec.satisfies("compiler=cuda"):
            selections["packages"] |= self.cuda_config()["packages"]

        return selections

    def hpcx_dir(self):
        return (
            f"/opt/nvidia/hpc_sdk/Linux_aarch64/{self.nvhpc_version}"
            f"/comm_libs/{self.cuda_version}/hpcx/latest"
        )

    def cuda_config(self):
        cuda_version = self.cuda_version
        if self.spec.satisfies("compiler=nvhpc"):
            return {
                "packages": {
                    "cuda": {
                        "externals": [
                            {
                                "spec": f"cuda@{cuda_version}",
                                "prefix": f"/opt/nvidia/hpc_sdk/Linux_aarch64/{self.nvhpc_version}/cuda/{cuda_version}",
                            }
                        ],
                        "buildable": False,
                    },
                }
            }
        return {
            "packages": {
                "cuda": {
                    "externals": [
                        {
                            "spec": f"cuda@{self.cuda_version}",
                            "prefix": f"/usr/local/cuda-{self.cuda_version}",
                        },
                    ],
                },
            }
        }

    def compute_compilers_section(self):
        if str(self.gcc_version) == "13.3.0":
            gcc_cfg = compiler_section_for(
                "gcc",
                [
                    compiler_def(
                        "gcc@13.3.0 languages:=c,c++,fortran",
                        "/usr/",
                        {"c": "gcc", "cxx": "g++", "fortran": "gfortran"},
                    )
                ],
            )
        else:
            gcc_cfg = compiler_section_for(
                "gcc",
                [
                    compiler_def(
                        f"gcc@{self.gcc_version} languages:=c,c++,fortran",
                        f"/lvs0/rccs-nghpcadu/share/spack/opt/spack/neoverse_v2/gcc-{self.gcc_version}",
                        {"c": "gcc", "cxx": "g++", "fortran": "gfortran"},
                    )
                ],
            )

        if self.spec.satisfies("compiler=cuda"):
            if str(self.cuda_version).split(".")[0] == "12":
                if str(self.cuda_version) == "12.9":
                    cuda_version = "12.9.1"
                if str(self.cuda_version) == "12.6":
                    cuda_version = "12.6.3"
                if str(self.cuda_version) == "12.3":
                    cuda_version = "12.3.2"
                cuda_cfg = compiler_section_for(
                    "cuda",
                    [
                        compiler_def(
                            f"cuda@{cuda_version}",
                            f"/lvs0/rccs-nghpcadu/share/spack/opt/spack/neoverse_v2/cuda-{cuda_version}",
                            {"c": "nvcc", "cxx": "nvcc"},
                        )
                    ],
                )
            else:
                cuda_cfg = compiler_section_for(
                    "cuda",
                    [
                        compiler_def(
                            f"cuda@{self.cuda_version}",
                            f"/usr/local/cuda-{self.cuda_version}",
                            {"c": "nvcc", "cxx": "nvcc"},
                        )
                    ],
                )
            return merge_dicts(cuda_cfg, gcc_cfg)
        if self.spec.satisfies("compiler=nvhpc"):
            return compiler_section_for(
                "nvhpc",
                [
                    compiler_def(
                        f"nvhpc@{self.nvhpc_version}",
                        # The SDK root, not .../compilers. spack's nvhpc
                        # package appends Linux_<arch>/<version>/compilers
                        # when locating libblas and liblapack, so a deeper
                        # prefix resolves to a path that does not exist and
                        # dependents receive an empty library list. The
                        # compiler drivers are given as absolute paths,
                        # since compiler_def joins bare names to the prefix.
                        "/opt/nvidia/hpc_sdk",
                        {
                            lang: f"/opt/nvidia/hpc_sdk/Linux_aarch64/{self.nvhpc_version}/compilers/bin/{exe}"
                            for lang, exe in (
                                ("c", "nvc"),
                                ("cxx", "nvc++"),
                                ("fortran", "nvfortran"),
                            )
                        },
                        extra_rpaths=[
                            f"/opt/nvidia/hpc_sdk/Linux_aarch64/{self.nvhpc_version}/math_libs/lib64",
                        ],
                    )
                ],
            )
        return gcc_cfg

    def system_specific_variables(self):
        pre_exec = "export SLURM_MPI_TYPE=pmix"
        if self.spec.satisfies("compiler=nvhpc"):
            pre_exec += (
                f"; source {self.hpcx_dir()}/hpcx-init.sh && hpcx_load"
                "; export OMPI_MCA_pml=ucx"
                "; export PMIX_MCA_psec=native"
            )
        return {
            "cuda_arch": "90",
            "queue": "qc-gh200",
            "pre_exec_cmds": pre_exec,
        }

    def compute_software_section(self):
        default_comp = self.spec.variants["compiler"][0]
        return {
            "software": {
                "packages": {
                    "default-compiler": {"pkg_spec": f"{default_comp}"},
                    "default-mpi": {"pkg_spec": "openmpi"},
                    "compiler-gcc": {"pkg_spec": "gcc"},
                    "compiler-nvhpc": {"pkg_spec": "nvhpc"},
                    "cublas-cuda": {"pkg_spec": "cublas"},
                    "blas": {"pkg_spec": "openblas"},
                    "lapack": {"pkg_spec": "openblas"},
                }
            }
        }
