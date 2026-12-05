# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# SPDX-License-Identifier: Apache-2.0

from types import SimpleNamespace

import pytest
from ramble.expander import Expander

import benchpark.spec
from benchpark.error import BenchparkError
from benchpark.paths import paths


@pytest.fixture
def allocation(monkeypatch):
    monkeypatch.syspath_prepend(str(paths.benchpark_root))
    from modifiers.allocation.modifier import Allocation, AttrDict

    modifier = Allocation("")
    modifier.set_usage_mode("standard")
    return modifier, AttrDict


def elcapitan(thp, hugetlbfs):
    spec = benchpark.spec.SystemSpec(
        "llnl-elcapitan cluster=tuolumne "
        + ("+thp " if thp else "~thp ")
        + ("+hugetlbfs" if hugetlbfs else "~hugetlbfs")
    ).concretize()
    spec.destdir = "/system"
    return spec


@pytest.mark.parametrize("scheduler", ["flux", "slurm"])
@pytest.mark.parametrize(
    "experiment_spec",
    [
        "kripke+rocm",
        "kripke+rocm~hugepages",
        "kripke+rocm+hugepages",
        "amg2023+rocm",
        "test.saxpy+rocm",
    ],
)
@pytest.mark.parametrize(
    "thp,hugetlbfs", [(False, False), (True, False), (False, True), (True, True)]
)
def test_system_hugepage_configuration(
    allocation, scheduler, experiment_spec, thp, hugetlbfs
):
    system_spec = elcapitan(thp, hugetlbfs)
    experiment = benchpark.spec.ExperimentSpec(experiment_spec).concretize().experiment
    use_hugepages = experiment.spec.satisfies("+hugepages")
    experiment.system_spec = system_spec
    if use_hugepages and not (thp or hugetlbfs):
        with pytest.raises(BenchparkError, match="Initialize a matching system"):
            experiment.compute_ramble_dict()
        return

    config = experiment.compute_ramble_dict()["ramble"]
    workload = next(iter(config["applications"][experiment.name]["workloads"].values()))
    name, experiment_config = next(iter(workload["experiments"].items()))
    package = config["software"]["packages"][experiment.name]["spack_pkg_spec"]
    assert "thp" not in package
    if experiment.name == "kripke":
        assert (
            "+hugetlbfs" if use_hugepages and hugetlbfs else "~hugetlbfs"
        ) in package
        assert experiment_config["variables"]["use_hugepages"] == int(use_hugepages)
        assert "{use_hugepages}" in name
    else:
        assert "hugetlbfs" not in package
        assert "hugepages" not in experiment.spec.variants
        assert "use_hugepages" not in experiment_config["variables"]

    runtime_env = experiment_config["env_vars"]["set"]
    assert runtime_env.get("HSA_XNACK") == (1 if use_hugepages else None)
    assert "HUGETLB_MORECORE" not in runtime_env

    system_config = system_spec.system.compute_dict()
    packages = system_config["auxiliary_software_files"]["packages"]["packages:"]
    assert "kripke" not in packages
    assert "hugetlbfs" not in str(packages["all"]["require"])

    system_variables = system_spec.system.compute_variables_section()["variables"]
    assert system_variables.get("hugepages") == ("512GB" if hugetlbfs else None)
    assert system_variables.get("thp") == ("always" if thp else None)
    assert "hugepages" not in experiment_config["variables"]
    assert "thp" not in experiment_config["variables"]

    modifier, attr_dict = allocation
    # Exercise each scheduler with the generated settings and a one-node request.
    variables = {
        **system_variables,
        **experiment_config["variables"],
        "scheduler": scheduler,
        "n_nodes": 1,
        "n_ranks": 4,
        "n_gpus": 4,
        "extra_batch_opts": "--exclusive",
        "extra_cmd_opts": "--label",
        "pre_exec_cmds": "echo ready",
    }
    values = attr_dict.from_predefined_variables(Expander(variables, None))
    modifier.determine_allocation(values)
    modifier.determine_scheduler_instructions(values)

    directive = "# flux: --setattr=" if scheduler == "flux" else "#SBATCH --"
    assert (f"{directive}thp=always" in values.allocation_directives) == thp
    assert (f"{directive}hugepages=512GB" in values.allocation_directives) == hugetlbfs
    assert "HSA_XNACK" not in values.pre_exec
    assert ("export HUGETLB_MORECORE=yes" in values.pre_exec) == (
        use_hugepages and hugetlbfs
    )
    assert "echo ready" in values.pre_exec
    assert "--exclusive" in values.allocation_directives
    assert "--label" in values.mpi_command
    assert "hugepages" not in values.mpi_command
    assert "thp=" not in values.mpi_command


@pytest.mark.parametrize("benchmark", ["amg2023", "test.saxpy"])
def test_unsupported_experiment_hugepages(benchmark):
    with pytest.raises(Exception, match="hugepages is not a valid variant"):
        benchpark.spec.ExperimentSpec(f"{benchmark}+hugepages").concretize()


@pytest.mark.parametrize("system", [None, "generic-x86"])
@pytest.mark.parametrize(
    "method",
    ["compute_applications_section_wrapper", "compute_package_section_wrapper"],
)
def test_hugepages_require_a_matching_system(system, method):
    experiment = (
        benchpark.spec.ExperimentSpec("kripke+hugepages").concretize().experiment
    )
    if system:
        experiment.system_spec = benchpark.spec.SystemSpec(system).concretize()
    with pytest.raises(BenchparkError, match="Initialize a matching system"):
        getattr(experiment, method)()


@pytest.mark.parametrize(
    "variables, message",
    [
        ({"scheduler": "mpi", "thp": "always"}, "require Flux or Slurm"),
        ({"scheduler": "flux", "thp": "invalid"}, "thp must be"),
    ],
)
def test_invalid_hugepage_requests(allocation, variables, message):
    modifier, attr_dict = allocation
    values = attr_dict.from_predefined_variables(Expander(variables, None))
    with pytest.raises(ValueError, match=message):
        modifier.determine_scheduler_instructions(values)


@pytest.mark.parametrize("scheduler", ["flux", "slurm"])
def test_opt_in_without_reservation_leaves_allocation_runtime_intact(
    allocation, scheduler
):
    modifier, attr_dict = allocation
    values = attr_dict.from_predefined_variables(
        Expander(
            {
                "scheduler": scheduler,
                "n_nodes": 1,
                "n_ranks": 1,
                "sys_cores_per_node": 1,
                "use_hugepages": 1,
                "pre_exec_cmds": "echo ready",
                "post_exec_cmds": "echo finished",
            },
            None,
        )
    )
    modifier.determine_allocation(values)
    modifier.determine_scheduler_instructions(values)
    assert "HUGETLB_MORECORE" not in values.pre_exec
    assert "HSA_XNACK" not in values.pre_exec
    assert "echo ready" in values.pre_exec
    assert values.post_exec == "echo finished"


@pytest.mark.parametrize("use_hugepages", [0, 1])
def test_allocation_preserves_hugepage_opt_in_in_names(allocation, use_hugepages):
    modifier, _ = allocation
    variables = {
        "scheduler": "flux",
        "n_nodes": 1,
        "n_ranks": 1,
        "sys_cores_per_node": 1,
        "use_hugepages": use_hugepages,
    }
    app = SimpleNamespace(
        expander=Expander(variables, None),
        variants={},
        define_variable=variables.__setitem__,
    )
    modifier.inherit_from_application(app)
    assert app.expander.expand_var("run_{use_hugepages}") == f"run_{use_hugepages}"


def test_baseline_and_thp_share_package_specs():
    packages = []
    for opt_in, thp, hugetlbfs in (
        (False, False, False),
        (False, True, False),
        (False, False, True),
        (False, True, True),
        (True, True, False),
    ):
        variant = "+hugepages" if opt_in else "~hugepages"
        experiment = (
            benchpark.spec.ExperimentSpec(f"kripke+rocm{variant}")
            .concretize()
            .experiment
        )
        experiment.system_spec = elcapitan(thp, hugetlbfs)
        packages.append(experiment.compute_ramble_dict()["ramble"]["software"])
    assert all(package == packages[0] for package in packages[1:])


def test_default_system_experiment_environment():
    system = benchpark.spec.SystemSpec("generic-x86").concretize().system
    experiment_spec = benchpark.spec.ExperimentSpec("kripke+hugepages").concretize()
    assert system.experiment_environment(experiment_spec) == {}


def test_system_environment_precedes_experiment_settings(monkeypatch):
    system_spec = elcapitan(True, False)
    monkeypatch.setattr(
        system_spec.system_class,
        "experiment_environment",
        lambda self, spec: {
            "MPICH_GPU_IPC_CACHE_MAX_SIZE": 1,
            "SYSTEM_SETTING": "kept",
        },
    )
    experiment = (
        benchpark.spec.ExperimentSpec(
            "kripke+rocm+hugepages+gpu-aware-mpi append_path=/test/append prepend_path=/test/prepend"
        )
        .concretize()
        .experiment
    )
    experiment.system_spec = system_spec
    experiment.compute_ramble_dict()
    assert experiment.env_vars["set"]["SYSTEM_SETTING"] == "kept"
    assert experiment.env_vars["set"]["MPICH_GPU_IPC_CACHE_MAX_SIZE"] == 1000
    assert experiment.env_vars["append"][0]["paths"]["PATH"] == "/test/append"
    assert experiment.env_vars["prepend"][0]["paths"]["PATH"] == "/test/prepend"
