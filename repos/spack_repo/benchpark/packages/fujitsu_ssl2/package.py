# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack.package import depends_on
from spack_repo.builtin.packages.fujitsu_ssl2.package import FujitsuSsl2 as BuiltinFujitsuSsl2


class FujitsuSsl2(BuiltinFujitsuSsl2):
    """Fujitsu SSL2 (Scientific Subroutine Library II) is Math library
    for Fujitsu compiler.
    Fujitsu SSL2 implementation only for Fujitsu compiler.
    Fujitsu SSL2 provides the function of blas, lapack and scalapack.
    """

    # The RIKEN systems declare fujitsu-ssl2 as an external with a compiler
    # (e.g. %fj@4.12.2), which needs the language dependencies.
    depends_on("c")
    depends_on("cxx")
    depends_on("fortran")
