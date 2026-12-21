# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from ramble.appkit import *


class UcxPerftest(ExecutableApplication):
    """ucx_perftest, the point-to-point benchmark that comes with UCX.

    It runs as a server and a client, which are the two ranks of one MPI
    launch (see ucx_perftest_pair.tpl).

    https://github.com/openucx/ucx
    """

    name = "ucx-perftest"

    tags("synthetic", "network-point-to-point", "network-latency-bound", "network-bandwidth-bound")

    ucp_workloads = [
        "tag_lat",
        "tag_bw",
        "tag_sync_lat",
        "tag_sync_bw",
        "ucp_put_lat",
        "ucp_put_bw",
        "ucp_get",
        "ucp_add",
        "ucp_fadd",
        "ucp_swap",
        "ucp_cswap",
        "ucp_am_lat",
        "ucp_am_bw",
        "stream_lat",
        "stream_bw",
    ]
    # These also need a device and a transport, -d and -x in additional_args
    uct_workloads = [
        "am_lat",
        "am_bw",
        "put_lat",
        "put_bw",
        "get",
        "add_lat",
        "add_mr",
        "fadd",
        "swap",
        "cswap",
    ]
    all_workloads = ucp_workloads + uct_workloads

    with when("package_manager_family=spack"):
        required_package("ucx")

    register_template("ucx_perftest_pair", src_path="ucx_perftest_pair.tpl", dest_path="ucx_perftest_pair.sh")

    executable("clean", "rm -f ucx_perftest.server", use_mpi=False)
    executable("run", "bash {ucx_perftest_pair}", use_mpi=True)

    for test in all_workloads:
        workload(test, executables=["clean", "run"])

    workload_variable("msg_size", default="8",
                      description="Message size in bytes (-s)",
                      workloads=all_workloads)
    workload_variable("iterations", default="1000000",
                      description="Number of iterations (-n)",
                      workloads=all_workloads)
    workload_variable("mem_type", default="host",
                      description="Memory type of the buffers (-m)",
                      workloads=all_workloads)
    workload_variable("additional_args", default="",
                      description="Further ucx_perftest options, given to both sides",
                      workloads=all_workloads)
    workload_variable("ucx_env", default="",
                      description="UCX settings for both sides, e.g. UCX_TLS=rc,self UCX_NET_DEVICES=mlx5_0:1",
                      workloads=all_workloads)
    workload_variable("test_args",
                      default="-t {workload_name} -s {msg_size} -n {iterations} -m {mem_type} {additional_args}",
                      description="ucx_perftest command line",
                      workloads=all_workloads)
    workload_variable("server_wait", default="5",
                      description="Seconds the client gives the server to start listening",
                      workloads=all_workloads)

    register_validator(
        name="two-ranks",
        predicate="{n_ranks} == 2",
        message="ucx_perftest requires 2 ranks: a server and a client.",
        fail_on_invalid=True,
    )

    # Final: iterations, latency (percentile, average, overall), bandwidth
    # (average, overall), message rate (average, overall)
    # (name, units, group_name)
    final_parts = [
        ("Iterations", "", "iters"),
        ("Latency Percentile", "us", "lat_pct"),
        ("Latency", "us", "lat_avg"),
        ("Latency Overall", "us", "lat_all"),
        ("Bandwidth", "MB/s", "bw_avg"),
        ("Bandwidth Overall", "MB/s", "bw_all"),
        ("Message Rate", "msg/s", "rate_avg"),
        ("Message Rate Overall", "msg/s", "rate_all"),
    ]
    final_regex = r"\s*Final:"
    for _, _, group in final_parts:
        final_regex += rf"\s+(?P<{group}>[0-9.]+)"

    for fom_name, units, group in final_parts:
        figure_of_merit(fom_name, fom_regex=final_regex, group_name=group, units=units)

    success_criteria("final-line", mode="string", match=r"\s*Final:", file="{log_file}")
