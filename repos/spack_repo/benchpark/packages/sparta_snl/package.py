# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)
from spack_repo.builtin.build_systems.cmake import CMakePackage
from spack_repo.builtin.build_systems.cuda import CudaPackage
from spack_repo.builtin.build_systems.rocm import ROCmPackage

from spack.package import *


class SpartaSnl(CMakePackage, CudaPackage, ROCmPackage):
    """SPARTA stands for Stochastic PArallel Rarefied-gas Time-accurate
    Analyzer
    """

    homepage = "https://sparta.github.io/"
    git = "https://github.com/sparta/sparta.git"

    tags = ["ecp", "ecp-apps", "e4s"]

    maintainers("rbberger")

    license("GPL-2.0-only")

    version("master", branch="master")
    version("20Jan2025", tag="20Jan2025")
    version("20260102", commit="478143bcc766083a100480a0a6e8a0c42c85e7e4")

    depends_on("c", type="build")
    depends_on("cxx", type="build")
    supported_packages = {
        "kokkos": {},
    }

    for pkg_name, pkg_options in supported_packages.items():
        variant(
            pkg_name,
            default=pkg_options.get("default", False),
            description="Activate the {} package".format(
                pkg_name.replace("-package", "")
            ),
            when=pkg_options.get("when", None),
        )

    variant("mpi", default=True, description="Build with mpi")
    variant("jpeg", default=False, description="Build with jpeg support")
    variant("png", default=False, description="Build with png support")

    variant("openmp", default=True, description="Build with OpenMP")

    variant("apu", default=False, description="Enable APU support", when="+kokkos+rocm")
    variant(
        "profiling", default=False, description="Enable Kokkos tools", when="+kokkos"
    )
    variant("shared", default=False, description="Build shared SPARTA libraries")
    variant("xpmem", default=False, description="Link with XPMEM")
    variant("hugetlbfs", default=False, description="Link with hugetlbfs")
    variant("python", default=False, description="Enable embedded Python support")
    variant("vtk", default=False, description="Enable VTK dump styles")
    variant("tests", default=False, description="Configure SPARTA regression tests")
    variant(
        "sparta_sizes",
        default="big",
        description="Integer sizes for counts and grid/surface identifiers",
        values=("small", "big", "bigbig"),
        multi=False,
    )

    depends_on("cmake@3.16:", type="build")

    depends_on("mpi", when="+mpi")
    depends_on("python+shared", when="+python")
    depends_on("python", when="+tests", type="build")
    depends_on("python", type="test")
    depends_on("vtk", when="+vtk")

    depends_on("kokkos+shared", when="+kokkos")
    depends_on("kokkos@5.0.2:", when="@master +kokkos")
    depends_on("kokkos@4.7.1:4", when="@20260102 +kokkos")
    depends_on("kokkos+openmp", when="+kokkos+openmp")
    depends_on("kokkos+rocm", when="+kokkos+rocm")
    depends_on("kokkos+wrapper", when="+kokkos+cuda")
    depends_on("kokkos+apu", when="+kokkos+apu")
    depends_on("kokkos-tools", when="+kokkos+profiling")
    depends_on("llvm-amdgpu", when="+rocm", type="build")

    depends_on("jpeg", when="+jpeg")
    depends_on("libpng", when="+png")

    for arch in CudaPackage.cuda_arch_values:
        depends_on(
            "kokkos+cuda cuda_arch=%s" % arch, when="+kokkos+cuda cuda_arch=%s" % arch
        )

    for arch in ROCmPackage.amdgpu_targets:
        depends_on(
            "kokkos+rocm amdgpu_target=%s" % arch,
            when="+kokkos+rocm amdgpu_target=%s" % arch,
        )

    conflicts("+rocm", when="+cuda")
    conflicts("+cuda", when="+rocm")
    conflicts("+cuda", when="~kokkos", msg="SPARTA requires Kokkos for CUDA support")
    conflicts("+rocm", when="~kokkos", msg="SPARTA requires Kokkos for ROCm support")
    conflicts(
        "+kokkos",
        when="@20Jan2025",
        msg="20Jan2025 lacks external Kokkos support; use @20260102 or @master",
    )
    conflicts("+python", when="@20Jan2025")
    conflicts("+vtk", when="@20Jan2025")
    conflicts(
        "+vtk",
        when="@20260102",
        msg="The VTK CMake package requires the current master source",
    )

    root_cmakelists_dir = "cmake"

    def flag_handler(self, name, flags):
        wrapper_flags = []
        build_system_flags = []

        if self.spec.satisfies("+mpi+cuda") or self.spec.satisfies("+mpi+rocm"):
            if self.spec.satisfies("^[virtuals=mpi] cray-mpich"):
                gtl_lib = self.spec["cray-mpich"].package.gtl_lib
                build_system_flags.extend(gtl_lib.get(name) or [])
            # hipcc is not wrapped, we need to pass the flags via the build
            # system.
            build_system_flags.extend(flags)
        else:
            wrapper_flags.extend(flags)

        if self.spec.satisfies("%llvm-amdgpu"):
            if name == "cxxflags":
                build_system_flags.append("-fdenormal-fp-math=ieee")
                if self.spec.satisfies("+cuda") or self.spec.satisfies("+rocm"):
                    build_system_flags.append("-fgpu-flush-denormals-to-zero")

        return (wrapper_flags, [], build_system_flags)

    def setup_run_environment(self, env):
        super().setup_run_environment(env)

        if self.spec.satisfies("+profiling"):
            env.set(
                "KOKKOS_TOOLS_LIBS",
                join_path(self.spec["kokkos-tools"].prefix, "lib64", "libkp_space_time_stack.so"),
            )

        if self.compiler.extra_rpaths:
            for rpath in self.compiler.extra_rpaths:
                env.prepend_path("LD_LIBRARY_PATH", rpath)

    def cmake_args(self):
        spec = self.spec

        args = [
            self.define(
                "SPARTA_ENABLE_TESTING",
                self.run_tests or spec.satisfies("+tests"),
            ),
            self.define_from_variant("BUILD_MPI", "mpi"),
            # Disabling FFT. Build configurations that require FFT enabled
            # must add the necessary FFT variants, dependencies, and experiment selections
            # to the Spack package
            self.define("PKG_FFT", False),
            self.define_from_variant("BUILD_JPEG", "jpeg"),
            self.define_from_variant("BUILD_PNG", "png"),
            self.define_from_variant("BUILD_SHARED_LIBS", "shared"),
            self.define_from_variant("PKG_PYTHON", "python"),
            self.define_from_variant("PKG_VTK", "vtk"),
        ]

        for pkg_name in self.supported_packages:
            option = "PKG_" + pkg_name.replace("-package", "").upper()
            args.append(self.define_from_variant(option, pkg_name))

        if spec.satisfies("+kokkos"):
            args.append(self.define("USE_EXTERNAL_KOKKOS", True))

        # Match the standard used to build external Kokkos (C++20 for Kokkos 5).
        cxxstd = (
            spec["kokkos"].variants["cxxstd"].value if spec.satisfies("+kokkos") else 17
        )
        args.append(self.define("CMAKE_CXX_STANDARD", cxxstd))

        compile_flags = [f"-DSPARTA_{spec.variants['sparta_sizes'].value.upper()}"]
        args.append(self.define("SPARTA_CXX_COMPILE_FLAGS", ";".join(compile_flags)))

        if spec.satisfies("+python"):
            args.append(self.define("Python_ROOT_DIR", spec["python"].prefix))
        if spec.satisfies("+python") or self.run_tests or spec.satisfies("+tests"):
            args.append(
                self.define("Python_EXECUTABLE", spec["python"].prefix.bin.python3)
            )
        if spec.satisfies("+vtk"):
            args.append(self.define("VTK_ROOT", spec["vtk"].prefix))

        if spec.satisfies("+jpeg"):
            args.append(self.define("JPEG_ROOT", spec["jpeg"].prefix))
        if spec.satisfies("+png"):
            args.append(self.define("PNG_ROOT", spec["libpng"].prefix))

        if spec.satisfies("+rocm"):
            args.append(self.define("CMAKE_CXX_COMPILER", spec["hip"].hipcc))
            args.append(self.define("HIP_PATH", spec["hip"].prefix))
            args.append(self.define("ROCM_PATH", spec["hip"].prefix))

        existing_ldflags = self.spec.compiler_flags.get("ldflags", [])
        extra = ""
        if spec.satisfies("+xpmem"):
            extra += " -lxpmem"
        if spec.satisfies("+hugetlbfs"):
            extra += " -lhugetlbfs"
        combined_ldflags = " ".join(existing_ldflags) + extra
        if combined_ldflags:
            args.append(f"-DCMAKE_EXE_LINKER_FLAGS={combined_ldflags}")

        return args

    def install(self, spec, prefix):
        super().install(spec, prefix)
        install_tree("examples", prefix.examples)
