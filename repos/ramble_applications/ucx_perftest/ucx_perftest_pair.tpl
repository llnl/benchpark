#!/bin/bash
# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

# Started on both ranks by the MPI launcher: rank 0 is the ucx_perftest
# server and rank 1 the client, so nothing here depends on the scheduler.
cd {experiment_run_dir} || exit 1

# SLURM_PROCID is last: under mpirun it is that of mpirun's own daemon.
for rank in $OMPI_COMM_WORLD_RANK $PMIX_RANK $PMI_RANK $FLUX_TASK_RANK $SLURM_PROCID; do
    break
done

if [ "$rank" = 0 ]; then
    hostname > ucx_perftest.server.tmp && mv ucx_perftest.server.tmp ucx_perftest.server
    exec env {ucx_env} ucx_perftest {test_args} > server.out 2>&1
elif [ "$rank" = 1 ]; then
    until [ -s ucx_perftest.server ]; do sleep 1; done
    sleep {server_wait}
    exec env {ucx_env} ucx_perftest $(cat ucx_perftest.server) {test_args}
else
    echo "ucx_perftest needs 2 ranks with a known rank number, got '$rank'" >&2
    exit 1
fi
