# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0


from packaging.version import Version

from benchpark.directives import maintainers, variant
from benchpark.openmpsystem import OpenMPCPUOnlySystem
from benchpark.paths import hardware_descriptions
from benchpark.rocmsystem import ROCmSystem
from benchpark.system import (
    JobQueue,
    System,
    compiler_def,
    compiler_section_for,
    merge_dicts,
)


class LlnlElcapitan(System):
    maintainers("pearce8", "nhanford", "rfhaque")

    id_to_resources = {
        "tioga": {
            "cpu_arch": "zen3",
            "rocm_arch": "gfx90a",
            "sys_cores_per_node": 56,
            "sys_cores_os_reserved_per_node": 8,
            "sys_cores_os_reserved_per_node_list": [0, 8, 16, 24, 32, 40, 48, 56],
            "sys_sockets_per_node": 2,
            "sys_gpus_per_node": 8,
            "sys_mem_per_node_GB": 512,
            "sys_cpu_mem_per_node_MB": 2048,
            "sys_gpu_mem_per_node_GB": 512,
            "sys_gpu_num_L1": 110,
            "sys_gpu_L1_KB": 16,
            "sys_gpu_L2_KB": 8192,
            "sys_cpu_L1_KB": 32,
            "sys_cpu_L2_KB": 512,  # 512 KB
            "sys_cpu_L3_MB": 32,  # 32MB
            "system_site": "llnl",
            "scheduler": "flux",
            "hardware_key": str(hardware_descriptions)
            + "/HPECray-zen3-MI250X-Slingshot/hardware_description.yaml",
            "queues": [JobQueue("pdebug", 720, 24)],
            "mount_points": ["/l/ssd", "/p/lustre1", "/p/lustre2", "/p/lustre3"],
        },
        "elcapitan": {
            "cpu_arch": "zen4",
            "rocm_arch": "gfx942",
            "sys_cores_per_node": 84,
            "sys_cores_os_reserved_per_node": 12,
            "sys_cores_os_reserved_per_node_list": [
                0,
                8,
                16,
                24,
                32,
                40,
                48,
                56,
                64,
                72,
                80,
                88,
            ],  # 3 cores reserved per socket
            "sys_gpus_per_node": None,  # Determined by "gpumode" variant
            "sys_sockets_per_node": 4,
            "sys_ccd_per_node": 12,
            "sys_xcd_per_node": 24,
            "sys_mem_per_node_GB": 512,
            "sys_cpu_mem_per_node_MB": 3072,
            "sys_gpu_mem_per_node_GB": 512,
            "sys_gpu_num_L1": 228,
            "sys_gpu_L1_KB": 32,
            "sys_gpu_L2_KB": 4096,
            "sys_gpu_L3_MB": 256,
            "sys_cpu_L1_KB": 32,  # 32KB for L1d and 32KB for L1i
            "sys_cpu_L2_KB": 1024,  # 512 KB
            "sys_cpu_L3_MB": 32,  # 32MB
            "system_site": "llnl",
            "scheduler": "flux",
            "hardware_key": str(hardware_descriptions)
            + "/HPECray-zen4-MI300A-Slingshot/hardware_description.yaml",
            "queues": [
                JobQueue("pdebug", 120, 32),
                JobQueue("pbatch", 1440, 4150),
                JobQueue("plarge", 1440, 11040),
            ],
            "mount_points": [
                "/l/ssd",
                "/p/lustre4",
                "rabbits_xfs_small",
                "rabbits_xfs_large",
                "rabbits_lustre_small",
                "rabbits_lustre_large",
                "rabbits_gfs2_small",
                "rabbits_gfs2_large",
            ],
        },
    }
    id_to_resources["tuolumne"] = id_to_resources["elcapitan"]
    id_to_resources["tuolumne"]["queues"] = [
        JobQueue("pdebug", 60, 16),
        JobQueue("pbatch", 1440, 256),
    ]
    id_to_resources["tuolumne"]["mount_points"] = [
        "/l/ssd",
        "/p/lustre5",
        "rabbits_xfs_small",
        "rabbits_xfs_large",
        "rabbits_lustre_small",
        "rabbits_lustre_large",
        "rabbits_gfs2_small",
        "rabbits_gfs2_large",
    ]

    variant(
        "cluster",
        default="tioga",
        values=("tioga", "elcapitan", "tuolumne"),
        description="Which cluster to run on",
    )
    variant(
        "gpumode",
        default="SPX",
        values=("SPX", "TPX", "CPX", "SPXALL", "TPXALL", "CPXALL"),
        description="compute partitioning modes for MI300A",
    )
    variant(
        "rocm",
        default="6.4.3",
        values=(
            "5.7.1",
            "6.2.4",
            "6.3.1",
            "6.4.0",
            "6.4.1",
            "6.4.2",
            "6.4.3",
            "7.1.1",
            "7.2.0",
            "7.2.1",
            "7.14",
            "10.2",
        ),
        description="ROCm version",
    )
    variant(
        "gtl",
        default=True,
        values=(True, False),
        description="Use GTL-enabled MPI",
    )
    variant(
        "compiler",
        default="cce",
        values=("cce", "gcc", "rocmcc"),
        description="Which compiler to use",
    )
    variant(
        "lapack",
        default="intel-oneapi-mkl",
        values=("intel-oneapi-mkl", "cray-libsci"),
        description="Which lapack to use",
    )
    variant(
        "blas",
        default="intel-oneapi-mkl",
        values=("intel-oneapi-mkl",),
        description="Which blas to use",
    )

    variant(
        "bank",
        default="none",
        values=("none", "guests", "asccasc", "lc", "fractale", "wbronze", "flask"),
        multi=False,
        description="Submit a job to a specific named bank",
    )

    variant(
        "queue",
        default="none",
        values=("none", "pbatch", "pdebug"),
        multi=False,
        description="Submit to queue other than the default queue (e.g. pdebug)",
    )

    variant(
        "mount_point",
        default="none",
        values=(
            "none",
            "/l/ssd",
            "/p/lustre1",
            "/p/lustre2",
            "/p/lustre3",
            "/p/lustre4",
            "/p/lustre5",
            "rabbits_xfs_small",
            "rabbits_xfs_large",
            "rabbits_lustre_small",
            "rabbits_lustre_large",
            "rabbits_gfs2_small",
            "rabbits_gfs2_large",
        ),
        multi=False,
        description="Which mount point to use for IO benchmarks",
    )

    variant(
        "spindle",
        default=False,
        values=(True, False),
        description="Use Spindle for improving the library-loading performance of dynamically linked HPC applications.",
    )

    variant(
        "thp",
        default=False,
        values=(True, False),
        description="Request transparent huge pages for the allocation",
    )

    variant(
        "hugetlbfs",
        default=False,
        values=(True, False),
        description="Reserve 512GB of huge pages per node for the allocation",
    )

    def __init__(self, spec):
        super().__init__(spec)
        self.programming_models = [ROCmSystem(), OpenMPCPUOnlySystem()]
        self.rocm_version = Version(self.spec.variants["rocm"][0])
        if self.rocm_version >= Version("7.14"):
            # rocm moved locations starting in 7.14
            self.rocm_prefix = f"/opt/rocm/core-{self.rocm_version}"
            self.rocm_llvm_prefix = f"{self.rocm_prefix}/lib/llvm"
        else:
            self.rocm_prefix = f"/opt/rocm-{self.rocm_version}"
            self.rocm_llvm_prefix = f"{self.rocm_prefix}/llvm"
        self.gtl_flag = self.spec.variants["gtl"][0]
        self.override_cce_shortpath = None
        self.rccl_version = None

        # TODO: Replace this with lookups into the working set
        if self.spec.satisfies("compiler=gcc"):
            self.gcc_version = Version("12.2.0")
            self.mpi_version = Version("9.0.1")
            # cray-mpich ships one GNU build per release, named for the GCC ABI
            # HPE built it with (not the gcc used here): ofi/gnu/11.2 for
            # cray-mpich 8.1.30 through 9.1.0 on the El Capitan systems.
            self.mpi_gnu_abi = "11.2"
        else:
            if self.rocm_version >= Version("10.0"):
                self.cce_version = Version("21.0.4")
                self.mpi_version = Version("9.1.0")
                # Modules for cce/21.0 named as cce/20.0, so do not change this
                self.override_cce_shortpath = Version("20.0")
                # No working self.rccl_version
                self.rccl_version = None
            elif self.rocm_version >= Version("7.14"):
                self.cce_version = Version("21.0.4")
                self.mpi_version = Version("9.1.0")
                # Modules for cce/21.0 named as cce/20.0, so do not change this
                self.override_cce_shortpath = Version("20.0")
                # No working self.rccl_version
                self.rccl_version = Version("7.14")
            elif self.rocm_version >= Version("7.2.0"):
                self.cce_version = Version("21.0.4")
                self.mpi_version = Version("9.1.0")
                # Modules for cce/21.0 named as cce/20.0, so do not change this
                self.override_cce_shortpath = Version("20.0")
                # No working self.rccl_version
                self.rccl_version = Version("7.2.0")
            elif self.rocm_version >= Version("7.0.0"):
                self.cce_version = Version("21.0.4")
                self.mpi_version = Version("9.1.0")
                # Modules for cce/21.0 named as cce/20.0, so do not change this
                self.override_cce_shortpath = Version("20.0")
                # No working self.rccl_version
                self.rccl_version = Version("7.1.1")
            elif self.rocm_version >= Version("6.4.0"):
                self.cce_version = Version("20.0.2")
                self.mpi_version = Version("9.0.1")
                self.rccl_version = Version("6.4.1")
            elif self.rocm_version >= Version("6.0.0"):
                self.cce_version = Version("18.0.1")
                self.mpi_version = Version("8.1.31")
                self.rccl_version = Version("6.3.1")
            else:
                self.cce_version = Version("16.0.0")
                self.mpi_version = Version("8.1.26")
                self.rccl_version = Version("5.4.3")
            self.short_cce_version = (
                f"{self.cce_version.major}.{self.cce_version.minor}"
                if self.override_cce_shortpath is None
                else self.override_cce_shortpath
            )
        if self.rocm_version >= Version("10.0"):
            self.pmi_version = Version("6.1.17")
            self.pals_version = Version("1.2.12")
            self.llvm_version = Version("24.0.0")
        elif self.rocm_version >= Version("7.14"):
            self.pmi_version = Version("6.1.17")
            self.pals_version = Version("1.2.12")
            self.llvm_version = Version("23.0.0")
        elif self.rocm_version >= Version("7.2.0"):
            self.pmi_version = Version("6.1.17")
            self.pals_version = Version("1.2.12")
            self.llvm_version = Version("22.0.0")
        elif self.rocm_version >= Version("7.1.0"):
            self.pmi_version = Version("6.1.17")
            self.pals_version = Version("1.2.12")
            self.llvm_version = Version("20.0.0")
        elif self.rocm_version >= Version("6.4.0"):
            self.pmi_version = Version("6.1.15.6")
            self.pals_version = Version("1.2.12")
            self.llvm_version = Version("19.0.0")
        elif self.rocm_version >= Version("6.0.0"):
            self.pmi_version = Version("6.1.15.6")
            self.pals_version = Version("1.2.12")
            self.llvm_version = Version("18.0.1")
        else:
            self.pmi_version = Version("6.1.12")
            self.pals_version = Version("1.2.9")
            self.llvm_version = Version("16.0.0")
        self.short_rocm_version = f"{self.rocm_version.major}.0"
        # Cray MPICH 9.1.0 only ships an AMD build for ROCm 7 (ofi/amd/7.0),
        # which ROCm 10 also has to link against
        self.mpich_amd_version = (
            "7.0" if self.rocm_version >= Version("7.0.0") else self.short_rocm_version
        )
        # TODO: Replace this with lookups into the working set

        attrs = self.id_to_resources.get(self.spec.variants["cluster"][0])
        for k, v in attrs.items():
            setattr(self, k, v)

        # MI300A modes
        if self.rocm_arch == "gfx942":
            if self.spec.satisfies("gpumode=SPX") or self.spec.satisfies(
                "gpumode=SPXALL"
            ):
                self.sys_gpus_per_node = 4
            elif self.spec.satisfies("gpumode=TPX") or self.spec.satisfies(
                "gpumode=TPXALL"
            ):
                self.sys_gpus_per_node = 12
            elif self.spec.satisfies("gpumode=CPX") or self.spec.satisfies(
                "gpumode=CPXALL"
            ):
                self.sys_gpus_per_node = 24
            else:
                raise ValueError(f"Invalid gpumode in spec: {self.spec}")

        mount_point = self.spec.variants["mount_point"][0]
        if mount_point not in self.mount_points + ["none"]:
            raise KeyError(
                f'"{mount_point}" is not a valid mount point for the cluster "{self.spec.variants["cluster"][0]}"'
            )
        if mount_point == "none":
            self.full_io_path = None
        elif "rabbits" in mount_point:
            self.full_io_path = (
                f"$DW_JOB_{''.join(mount_point.lstrip('rabbits_').split('_'))}"
                + "/test.bat"
            )
        else:
            self.full_io_path = mount_point + "/$USER/test.bat"

    def compute_packages_section(self):
        selections = {
            "packages": {
                "all": {"require": [{"spec": "target=x86_64:"}]},
                "tar": {"externals": [{"spec": "tar@1.30", "prefix": "/usr"}]},
                "coreutils": {
                    "externals": [{"spec": "coreutils@8.30", "prefix": "/usr"}]
                },
                "libtool": {"externals": [{"spec": "libtool@2.4.6", "prefix": "/usr"}]},
                "flex": {"externals": [{"spec": "flex@2.6.1+lex", "prefix": "/usr"}]},
                "openssl": {
                    "externals": [
                        {"spec": "openssl@1.1.1k", "prefix": "/usr"},
                        {"spec": "openssl@=3.5.5", "prefix": "/usr"},
                    ]
                },
                "m4": {"externals": [{"spec": "m4@1.4.18", "prefix": "/usr"}]},
                "groff": {"externals": [{"spec": "groff@1.22.3", "prefix": "/usr"}]},
                "cmake": {
                    "externals": [
                        {"spec": "cmake@3.20.2", "prefix": "/usr"},
                        {"spec": "cmake@3.23.1", "prefix": "/usr/tce"},
                        {"spec": "cmake@3.24.2", "prefix": "/usr/tce"},
                    ],
                    "buildable": False,
                },
                "elfutils": {
                    "externals": [{"spec": "elfutils@0.190", "prefix": "/usr"}],
                    "buildable": False,
                },
                "papi": {
                    "externals": [{"spec": "papi@5.6.0.0", "prefix": "/usr"}],
                    "buildable": False,
                },
                "unwind": {
                    "externals": [{"spec": "unwind@8.0.1", "prefix": "/usr"}],
                    "buildable": False,
                },
                "pkgconf": {"externals": [{"spec": "pkgconf@1.4.2", "prefix": "/usr"}]},
                "curl": {
                    "externals": [
                        {"spec": "curl@7.61.1+gssapi+ldap+nghttp2", "prefix": "/usr"}
                    ]
                },
                "gmake": {"externals": [{"spec": "gmake@4.2.1", "prefix": "/usr"}]},
                "subversion": {
                    "externals": [{"spec": "subversion@1.10.2", "prefix": "/usr"}]
                },
                "diffutils": {
                    "externals": [{"spec": "diffutils@3.6", "prefix": "/usr"}]
                },
                "swig": {"externals": [{"spec": "swig@3.0.12", "prefix": "/usr"}]},
                "gawk": {"externals": [{"spec": "gawk@4.2.1", "prefix": "/usr"}]},
                "binutils": {
                    "externals": [
                        {"spec": "binutils@=2.30.128~gold+headers", "prefix": "/usr"}
                    ]
                },
                "findutils": {
                    "externals": [{"spec": "findutils@4.6.0", "prefix": "/usr"}]
                },
                "git-lfs": {
                    "externals": [
                        {"spec": "git-lfs@2.11.0", "prefix": "/usr/tce"},
                        {"spec": "git-lfs@=3.4.1", "prefix": "/usr"},
                    ]
                },
                "ccache": {"externals": [{"spec": "ccache@3.7.7", "prefix": "/usr"}]},
                "automake": {
                    "externals": [{"spec": "automake@1.16.1", "prefix": "/usr"}]
                },
                "cvs": {"externals": [{"spec": "cvs@1.11.23", "prefix": "/usr"}]},
                "git": {
                    "externals": [
                        {"spec": "git@2.43.7", "prefix": "/usr"},
                        {"spec": "git@2.31.1+tcltk", "prefix": "/usr"},
                        {"spec": "git@2.29.1+tcltk", "prefix": "/usr/tce"},
                    ]
                },
                "openssh": {"externals": [{"spec": "openssh@8.0p1", "prefix": "/usr"}]},
                "autoconf": {
                    "externals": [{"spec": "autoconf@2.69", "prefix": "/usr"}]
                },
                "texinfo": {"externals": [{"spec": "texinfo@6.5", "prefix": "/usr"}]},
                "bison": {"externals": [{"spec": "bison@3.0.4", "prefix": "/usr"}]},
                "python": {
                    "buildable": False,
                    "externals": [
                        {
                            "spec": "python@3.9.12",
                            "prefix": "/usr/tce/packages/python/python-3.9.12",
                        },
                        {
                            "spec": "python@3.11.5",
                            "prefix": "/usr/tce/packages/python/python-3.11.5",
                        },
                        {
                            "spec": "python@3.12.2",
                            "prefix": "/usr/tce/packages/python/python-3.12.2",
                        },
                    ],
                },
                "unzip": {
                    "buildable": False,
                    "externals": [{"spec": "unzip@6.0", "prefix": "/usr"}],
                },
                "hypre": {"variants": f"amdgpu_target={self.rocm_arch}"},
                "hwloc": {
                    "buildable": False,
                    "externals": [{"spec": "hwloc@=2.14.0", "prefix": "/usr"}],
                },
                "fftw": {"buildable": False},
                "intel-oneapi-mkl": {
                    "externals": [
                        {
                            "spec": "intel-oneapi-mkl@2023.2.0",
                            "prefix": "/opt/intel/oneapi",
                        }
                    ],
                    "buildable": False,
                },
                "fftw-api": {
                    "buildable": False,
                    "require": "intel-oneapi-mkl",
                },
                "mpi": {"require": "cray-mpich-gtl"},
                "libfabric": {
                    "externals": [
                        {
                            "spec": "libfabric@=2.6.0 fabrics=cxi,efa,lnx,psm2,psm3,shm,sockets,tcp,udp,usnic,verbs",
                            "prefix": "/usr",
                        }
                    ],
                    "buildable": False,
                },
                "ncurses": {
                    "externals": [{"spec": "ncurses@6.1.20180224", "prefix": "/usr"}],
                    "buildable": False,
                },
                "libxcrypt": {
                    "externals": [{"spec": "libxcrypt@4.1.1", "prefix": "/usr"}],
                    "buildable": False,
                },
                "opengl": {
                    "externals": [{"spec": "opengl@4.5", "prefix": "/usr"}],
                    "buildable": False,
                },
            }
        }

        selections["packages"] |= self.rocm_config()["packages"]

        selections["packages"] |= self.mpi_config()["packages"]

        if self.spec.satisfies("compiler=cce"):
            selections["packages"] |= {
                "cray-libsci": {
                    "externals": [
                        {
                            "spec": "cray-libsci@25.09.0%cce",
                            "prefix": "/opt/cray/pe/libsci/25.09.0/cray/20.0/x86_64/",
                        }
                    ]
                }
            }
        elif self.spec.satisfies("compiler=gcc"):
            selections["packages"] |= {
                "cray-libsci": {
                    "externals": [
                        {
                            "spec": "cray-libsci@25.09.0%gcc",
                            "prefix": "/opt/cray/pe/libsci/25.09.0/gnu/12.2/x86_64/",
                        }
                    ]
                }
            }

        return selections

    def compiler_weighting_cfg(self):
        compiler = self.spec.variants["compiler"][0]

        if compiler == "cce":
            prefs = {"one_of": ["%cce", "%gcc"], "when": "%c"}
            return {"packages": {"all": {"require": [prefs]}}}
        elif compiler == "gcc":
            prefs = {"one_of": ["%gcc"], "when": "%c"}
            return {"packages": {"all": {"require": [prefs]}}}
        elif compiler == "rocmcc":
            prefs = {"one_of": ["%rocmcc", "%gcc"], "when": "%c"}
            return {"packages": {"all": {"require": [prefs]}}}
        else:
            raise ValueError(f"Unexpected value for compiler: {compiler}")

    def compute_compilers_section(self):
        cfg = compiler_section_for(
            "gcc",
            [
                compiler_def(
                    "gcc@12.2.0 languages=c,c++,fortran",
                    "/opt/cray/pe/gcc/12.2.0/",
                    {"c": "gcc", "cxx": "g++", "fortran": "gfortran"},
                    flags={
                        "ldflags": (
                            f"-Wl,-rpath-link,/opt/cray/pe/pmi/{self.pmi_version}/lib "
                            f"-Wl,-rpath-link,/opt/cray/pe/pals/{self.pals_version}/lib"
                        )
                    },
                )
            ],
        )

        # gcc because we want llvm-amdgpu for hip, even if using gcc for c
        if (
            self.spec.satisfies("compiler=gcc")
            or self.spec.satisfies("compiler=cce")
            or self.spec.satisfies("compiler=rocmcc")
        ):
            cfg = merge_dicts(cfg, self.rocm_cce_compiler_cfg())

        return merge_dicts(cfg, self.compiler_weighting_cfg())

    def mpi_config(self):
        gtl = self.spec.variants["gtl"][0]

        if self.spec.satisfies("compiler=cce"):
            dont_use_gtl = {
                "gtl_lib_path": f"/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
                "ldflags": f"-L/opt/cray/pe/mpich/{self.mpi_version}/ofi/crayclang/{self.short_cce_version}/lib -lmpi -L/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib -Wl,-rpath=/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
            }

            use_gtl = {
                "gtl_flags": "$MV2_COMM_WORLD_LOCAL_RANK",
                "gtl_cutoff_size": "4096",
                "fi_cxi_ats": "0",
                "gtl_lib_path": f"/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
                "gtl_libs": "libmpi_gtl_hsa",
                "ldflags": f"-L/opt/cray/pe/mpich/{self.mpi_version}/ofi/crayclang/{self.short_cce_version}/lib -lmpi -L/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib -Wl,-rpath=/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib -lmpi_gtl_hsa",
            }

            if gtl:
                gtl_spec = "+gtl"
                gtl_cfg = use_gtl
            else:
                gtl_spec = "~gtl"
                gtl_cfg = dont_use_gtl

            return {
                "packages": {
                    "cray-mpich": {
                        "externals": [
                            {
                                "spec": f"cray-mpich@{self.mpi_version}{gtl_spec}+wrappers %cce@{self.cce_version}",
                                "prefix": f"/opt/cray/pe/mpich/{self.mpi_version}/ofi/crayclang/{self.short_cce_version}",
                                "extra_attributes": gtl_cfg,  # Assuming `gtl_cfg` is already defined elsewhere
                            }
                        ]
                    }
                }
            }
        elif self.spec.satisfies("compiler=rocmcc"):
            dont_use_gtl = {
                "gtl_lib_path": f"/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
                "ldflags": f"-L/opt/cray/pe/mpich/{self.mpi_version}/ofi/amd/{self.mpich_amd_version}/lib -lmpi "
                f"-L/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib "
                f"-Wl,-rpath=/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
            }

            use_gtl = {
                "gtl_cutoff_size": "4096",
                "fi_cxi_ats": "0",
                "gtl_lib_path": f"/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
                "gtl_libs": "libmpi_gtl_hsa",
                "ldflags": f"-L/opt/cray/pe/mpich/{self.mpi_version}/ofi/amd/{self.mpich_amd_version}/lib -lmpi "
                f"-L/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib "
                f"-Wl,-rpath=/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib -lmpi_gtl_hsa",
            }

            if gtl:
                gtl_spec = "+gtl"
                gtl_cfg = use_gtl
            else:
                gtl_spec = "~gtl"
                gtl_cfg = dont_use_gtl

            return {
                "packages": {
                    "cray-mpich": {
                        "externals": [
                            {
                                "spec": f"cray-mpich@{self.mpi_version}{gtl_spec}+wrappers %rocmcc@{self.rocm_version}",
                                "prefix": f"/opt/cray/pe/mpich/{self.mpi_version}/ofi/amd/{self.mpich_amd_version}",
                                "extra_attributes": gtl_cfg,
                            }
                        ]
                    }
                }
            }

        elif self.spec.satisfies("compiler=gcc"):
            if gtl:
                gtl_spec = "+gtl"
            else:
                gtl_spec = "~gtl"

            return {
                "packages": {
                    "cray-mpich": {
                        "externals": [
                            {
                                "spec": f"cray-mpich@{self.mpi_version}{gtl_spec}+wrappers %gcc@{self.gcc_version}",
                                "prefix": f"/opt/cray/pe/mpich/{self.mpi_version}/ofi/gnu/{self.mpi_gnu_abi}",
                                "extra_attributes": {
                                    "gtl_lib_path": f"/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
                                    "ldflags": f"-L/opt/cray/pe/mpich/{self.mpi_version}/ofi/gnu/{self.mpi_gnu_abi}/lib -lmpi -L/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib -Wl,-rpath=/opt/cray/pe/mpich/{self.mpi_version}/gtl/lib",
                                    "gtl_libs": "libmpi_gtl_hsa",
                                },
                            }
                        ]
                    }
                }
            }

    def rocm_config(self):
        return {
            "packages": {
                "blas": {"require": [f"{self.spec.variants['blas'][0]}"]},
                "lapack": {"require": [f"{self.spec.variants['lapack'][0]}"]},
                "hipfft": {
                    "externals": [
                        {
                            "spec": f"hipfft@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocfft": {
                    "externals": [
                        {
                            "spec": f"rocfft@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocprim": {
                    "externals": [
                        {
                            "spec": f"rocprim@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocrand": {
                    "externals": [
                        {
                            "spec": f"rocrand@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocsparse": {
                    "externals": [
                        {
                            "spec": f"rocsparse@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocthrust": {
                    "externals": [
                        {
                            "spec": f"rocthrust@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hip": {
                    "externals": [
                        {
                            "spec": f"hip@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hsa-rocr-dev": {
                    "externals": [
                        {
                            "spec": f"hsa-rocr-dev@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocprofiler-sdk": {
                    "externals": [
                        {
                            "spec": f"rocprofiler-sdk@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "comgr": {
                    "externals": [
                        {
                            "spec": f"comgr@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hiprand": {
                    "externals": [
                        {
                            "spec": f"hiprand@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hipsparse": {
                    "externals": [
                        {
                            "spec": f"hipsparse@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hipblas": {
                    "externals": [
                        {
                            "spec": f"hipblas@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hipsolver": {
                    "externals": [
                        {
                            "spec": f"hipsolver@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "hsakmt-roct": {
                    "externals": [
                        {
                            "spec": f"hsakmt-roct@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "roctracer-dev-api": {
                    "externals": [
                        {
                            "spec": f"roctracer-dev-api@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocminfo": {
                    "externals": [
                        {
                            "spec": f"rocminfo@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "llvm": {
                    "externals": [
                        {
                            "spec": f"llvm@{self.llvm_version}",
                            "prefix": self.rocm_llvm_prefix,
                        },
                    ],
                    "buildable": False,
                },
                "rocblas": {
                    "externals": [
                        {
                            "spec": (
                                f"rocblas@{self.rocm_version} "
                                f"amdgpu_target={self.rocm_arch}"
                            ),
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rocsolver": {
                    "externals": [
                        {
                            "spec": f"rocsolver@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
                "rccl": {
                    "externals": [
                        {
                            "spec": f"rccl@{self.rocm_version}",
                            "prefix": self.rocm_prefix,
                        }
                    ],
                    "buildable": False,
                },
            }
        }

    def rocm_cce_compiler_cfg(self):
        cce_rocmcc = self.spec.variants["compiler"][0] in ["cce", "rocmcc"]
        rpaths = [
            f"{self.rocm_prefix}/lib",
            "/opt/cray/pe/gcc-libs",
        ]
        if cce_rocmcc:
            rpaths.append(f"/opt/cray/pe/cce/{self.cce_version}/cce/x86_64/lib")
        # self.rccl_version non-existent for rocm7
        if self.rccl_version:
            rpaths.append(
                f"/collab/usr/global/tools/rccl/toss_4_x86_64_ib_cray/rocm-{self.rccl_version}/install/lib"
            )
        # Avoid libunwind.so.1 error on tioga
        if cce_rocmcc and self.spec.variants["cluster"][0] in ["tioga", "tuolumne"]:
            # cce/21 does not have libunwind.so.1
            unwind_path = (
                f"/opt/cray/pe/cce/{self.cce_version}/cce-clang/x86_64/lib/"
                if self.cce_version <= Version("20.0.0")
                else "/opt/cray/pe/cce/20.0.0/cce-clang/x86_64/lib/"
            )
            rpaths.append(unwind_path)

        cfgs = []
        # Always need an instance of llvm-gpu as an external. Sometimes as a compiler
        # and sometimes just for ROCm support
        cce_path = (
            f"/opt/cray/pe/cce/{self.cce_version}/cce/x86_64/lib:" if cce_rocmcc else ""
        )
        rocmcc_entry = compiler_def(
            f"llvm-amdgpu@{self.rocm_version}",
            self.rocm_llvm_prefix,
            {"c": "amdclang", "cxx": "amdclang++", "fortran": "amdflang"},
            modules=[f"rocm/{self.rocm_version}"],
            extra_rpaths=list(rpaths),
            env={
                "set": {"RFE_811452_DISABLE": "1"},
                "append_path": {"LD_LIBRARY_PATH": "/opt/cray/pe/gcc-libs"},
                "prepend_path": {
                    "LD_LIBRARY_PATH": f"{cce_path}/opt/cray/pe/pmi/{self.pmi_version}/lib:/opt/cray/pe/pals/{self.pals_version}/lib",
                    "LIBRARY_PATH": f"{self.rocm_prefix}/lib",
                },
            },
        )
        cfgs.append(compiler_section_for("llvm-amdgpu", [rocmcc_entry]))
        if self.spec.satisfies("compiler=cce"):
            cce_entry = compiler_def(
                f"cce@{self.cce_version}-rocm{self.rocm_version}",
                f"/opt/cray/pe/cce/{self.cce_version}/",
                {"c": "craycc", "cxx": "crayCC", "fortran": "crayftn"},
                modules=[f"cce/{self.cce_version}"],
                extra_rpaths=list(rpaths),
                env={
                    "prepend_path": {
                        "LD_LIBRARY_PATH": f"{cce_path}{self.rocm_prefix}/lib:/opt/cray/pe/pmi/{self.pmi_version}/lib:/opt/cray/pe/pals/{self.pals_version}/lib"
                    }
                },
            )
            cfgs.append(compiler_section_for("cce", [cce_entry]))
        return merge_dicts(*cfgs)

    def experiment_environment(self, experiment_spec):
        if experiment_spec.satisfies("+hugepages") and (
            self.spec.satisfies("+thp") or self.spec.satisfies("+hugetlbfs")
        ):
            return {"HSA_XNACK": 1}
        return {}

    def system_specific_variables(self):
        opts = super().system_specific_variables()

        if self.rccl_version is not None:
            opts["rccl_net_plugin"] = (
                "/collab/usr/global/tools/rccl/toss_4_x86_64_ib_cray/"
                f"rocm-{self.rccl_version}/install/lib/librccl-net.so"
            )

        extra_batch_opts = []

        if self.spec.satisfies("+thp"):
            opts["thp"] = "always"
        if self.spec.satisfies("+hugetlbfs"):
            opts["hugepages"] = "512GB"

        if not self.spec.variants["spindle"][0]:
            extra_batch_opts.append("-o spindle.level=off")

        if self.rocm_arch == "gfx942":
            # MI300A modes
            gpumode = self.spec.variants["gpumode"][0]
            if gpumode in ("SPX", "SPXALL"):
                gpu_factor = 1
            elif gpumode in ("TPX", "TPXALL"):
                gpu_factor = 3
            elif gpumode in ("CPX", "CPXALL"):
                gpu_factor = 6
            extra_batch_opts.append(f"--amd-gpumode={gpumode}")
            extra_batch_opts.append("--conf=resource.rediscover=true")

            # Rabbits
            mt_point = self.spec.variants["mount_point"][0]
            if mt_point != "none" and "rabbits" in mt_point:
                extra_batch_opts.append(f"-S dw={mt_point.lstrip('rabbits_')}")

            opts.update(
                {
                    "gpu_factor": gpu_factor,
                }
            )
        opts.update(
            {
                "extra_batch_opts": "\n".join(extra_batch_opts),
            }
        )
        return opts

    def compute_software_section(self):
        """This is somewhat vestigial: for the Tioga config that is committed
        to the repo, multiple instances of mpi/compilers are stored and
        and these variables were used to choose consistent dependencies.
        The configs generated by this class should only ever have one
        instance of MPI etc., so there is no need for that. The experiments
        will fail if these variables are not defined though, so for now
        they are still generated (but with more-generic values).
        """
        default_compiler = "gcc"
        if self.spec.satisfies("compiler=cce"):
            default_compiler = "cce"
        elif self.spec.satisfies("compiler=rocmcc"):
            default_compiler = "llvm-amdgpu"

        return {
            "software": {
                "packages": {
                    "default-compiler": {"pkg_spec": default_compiler},
                    "default-mpi": {"pkg_spec": "cray-mpich"},
                    "compiler-rocm": {"pkg_spec": "cce"},
                    "compiler-amdclang": {"pkg_spec": "clang"},
                    "compiler-gcc": {"pkg_spec": "gcc"},
                    "mpi-rocm-gtl": {"pkg_spec": "cray-mpich+gtl"},
                    "mpi-rocm-no-gtl": {"pkg_spec": "cray-mpich~gtl"},
                    "mpi-gcc": {"pkg_spec": "cray-mpich+gtl"},
                    "blas": {"pkg_spec": f"{self.spec.variants['blas'][0]}"},
                    "blas-rocm": {"pkg_spec": "rocblas"},
                    "lapack": {"pkg_spec": f"{self.spec.variants['lapack'][0]}"},
                    "lapack-oneapi": {"pkg_spec": "intel-oneapi-mkl"},
                    "lapack-rocm": {"pkg_spec": "rocsolver"},
                }
            }
        }
