# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

from spack.package import filter_file, when
from spack_repo.builtin.packages.numactl.package import Numactl as BuiltinNumactl


class Numactl(BuiltinNumactl):
    """NUMA support for Linux"""

    @when("%nvhpc")
    def patch(self):
        super().patch()

        # Extend the upstream NVHPC workaround to newer versions.
        # Proposed upstream in spack/spack-packages#8389.
        if self.spec.satisfies("@2.0.15:"):
            filter_file("numa_sched_setaffinity_v1_int", "numa_sched_setaffinity_v1", "libnuma.c")
            filter_file("numa_sched_setaffinity_v2_int", "numa_sched_setaffinity_v2", "libnuma.c")
            filter_file("numa_sched_getaffinity_v2_int", "numa_sched_getaffinity_v2", "libnuma.c")
