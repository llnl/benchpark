# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack.package import EnvironmentModifications, Spec, depends_on
from spack_repo.builtin.packages.fujitsu_mpi.package import FujitsuMpi as BuiltinFujitsuMpi


class FujitsuMpi(BuiltinFujitsuMpi):
    """Fujitsu MPI implementation only for Fujitsu compiler."""

    # The RIKEN systems declare fujitsu-mpi as an external with a compiler
    # (e.g. %fj@4.12.2), which needs the language dependencies.
    depends_on("c")
    depends_on("cxx")
    depends_on("fortran")

    def setup_dependent_build_environment(
        self, env: EnvironmentModifications, dependent_spec: Spec
    ) -> None:
        # The builtin method reads spack_cc/cxx/fc/f77 unconditionally and
        # fails for a dependent without all three languages, such as
        # osu-micro-benchmarks (no Fortran). Set only those that exist, as
        # the builtin openmpi does.
        dependent_module = dependent_spec.package.module
        for var_name, attr_name in (
            ("OMPI_CC", "spack_cc"),
            ("OMPI_CXX", "spack_cxx"),
            ("OMPI_FC", "spack_fc"),
            ("OMPI_F77", "spack_f77"),
        ):
            if hasattr(dependent_module, attr_name):
                env.set(var_name, getattr(dependent_module, attr_name))
        if self.spec.satisfies("%gcc"):
            env.set("MPI_C_COMPILER", self.prefix.bin.mpicc)
            env.set("MPI_CXX_COMPILER", self.prefix.bin.mpicxx)
            env.set("MPI_Fortran_COMPILER", self.prefix.bin.mpifort)
        else:
            env.set("MPI_C_COMPILER", self.prefix.bin.mpifcc)
            env.set("MPI_CXX_COMPILER", self.prefix.bin.mpiFCC)
            env.set("MPI_Fortran_COMPILER", self.prefix.bin.mpifrt)
