# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from spack.package import *
from spack_repo.builtin.packages.py_scaffold.package import (
    PyScaffold as BuiltinPyScaffold,
)


class PyScaffold(BuiltinPyScaffold):
    """Scale-Free Fractal benchmark"""

    @run_after("install")
    def write_pip_requirements(self):
        """Install requirements for the subsequent Ramble pip phase."""
        if not (self.spec.satisfies("+cuda") or self.spec.satisfies("+rocm")):
            return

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

        requirements_dir = join_path(self.prefix.share, "py-scaffold")
        mkdirp(requirements_dir)
        with open(
            join_path(requirements_dir, "requirements.txt"), "w", encoding="utf-8"
        ) as f:
            f.write("\n".join(pip_options + [scaffold_req] + extra_reqs) + "\n")

    def setup_build_environment(self, env):
        super().setup_build_environment(env)

        for rpath in self.compiler.extra_rpaths:
            env.prepend_path("LD_LIBRARY_PATH", rpath)

        if self.spec.satisfies("+mpi"):
            mpi_attrs = self.spec["mpi"].extra_attributes
            if "ldflags" in mpi_attrs:
                env.append_flags("LDFLAGS", mpi_attrs["ldflags"])
            if "gtl_lib_path" in mpi_attrs:
                env.prepend_path("LD_LIBRARY_PATH", mpi_attrs["gtl_lib_path"])

    def setup_run_environment(self, env):
        super().setup_run_environment(env)

        if self.spec.satisfies("+mpi"):
            mpi_attrs = self.spec["mpi"].extra_attributes
            if "gtl_lib_path" in mpi_attrs:
                # Avoid gtl error
                env.prepend_path("LD_LIBRARY_PATH", mpi_attrs["gtl_lib_path"])

        for rpath in self.compiler.extra_rpaths:
            env.prepend_path("LD_LIBRARY_PATH", rpath)
