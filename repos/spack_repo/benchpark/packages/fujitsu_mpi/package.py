# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack.package import depends_on
from spack_repo.builtin.packages.fujitsu_mpi.package import FujitsuMpi as BuiltinFujitsuMpi


class FujitsuMpi(BuiltinFujitsuMpi):
    """Fujitsu MPI implementation only for Fujitsu compiler."""

    # The RIKEN systems declare fujitsu-mpi as an external with a compiler
    # (e.g. %fj@4.12.2), which needs the language dependencies.
    depends_on("c")
    depends_on("cxx")
    depends_on("fortran")
