# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

import os

from spack.package import *
from spack_repo.builtin.packages.lammps.package import Lammps as BuiltinLammps


class Lammps(BuiltinLammps):

    variant(
        "apu",
        default=False,
        description="Enable APU support",
        when="@20250204: +kokkos+rocm",
    )
    variant(
        "kokkos-tools", default=False, description="Enable Kokkos tools", when="+kokkos"
    )
    variant("xpmem", default=False, description="Enable xpmem")
    variant("hugetlbfs", default=False, description="Enable hugetlbfs")

    depends_on("kokkos@5.3:", when="@20260930: +kokkos +cuda")
    depends_on("kokkos-tools", when="+kokkos+kokkos-tools")
    # Normally, kokkos should independently control whether to enable/disable apu support
    # However, we want to provide users an option to control that from lammps directly,
    # hence the following dependency
    depends_on("kokkos+apu", when="+kokkos+apu")

    def flag_handler(self, name, flags):
        wrapper_flags, x, build_system_flags = super().flag_handler(name, flags)

        if self.spec.satisfies("%llvm-amdgpu"):
            if name == "cxxflags":
                build_system_flags.append("-fdenormal-fp-math=ieee")
                if self.spec.satisfies("+cuda") or self.spec.satisfies("+rocm"):
                    build_system_flags.append("-fgpu-flush-denormals-to-zero")

        return (wrapper_flags, x, build_system_flags)

    def setup_run_environment(self, env):
        super().setup_run_environment(env)

        if self.spec.satisfies("+kokkos-tools"):
            tools_prefix = self.spec["kokkos-tools"].prefix
            tools_library = "libkp_space_time_stack.so"
            lib_dir = (
                tools_prefix.lib
                if os.path.exists(join_path(tools_prefix.lib, tools_library))
                else tools_prefix.lib64
            )
            env.set("KOKKOS_TOOLS_LIBS", join_path(lib_dir, tools_library))

        if self.compiler.extra_rpaths:
            for rpath in self.compiler.extra_rpaths:
                env.prepend_path("LD_LIBRARY_PATH", rpath)

    def cmake_args(self):
        args = super().cmake_args()

        existing_ldflags = self.spec.compiler_flags.get("ldflags", [])
        extra = ""
        if self.spec.satisfies("+xpmem"):
            extra += " -lxpmem"
        if self.spec.satisfies("+hugetlbfs"):
            extra += " -lhugetlbfs"
        combined_ldflags = " ".join(existing_ldflags) + extra
        if combined_ldflags:
            args.append(f"-DCMAKE_EXE_LINKER_FLAGS={combined_ldflags}")

        return args

    def install(self, spec, prefix):
        super().install(spec, prefix)
        mkdirp(prefix.src)
        install_tree(self.stage.source_path, prefix.src)
