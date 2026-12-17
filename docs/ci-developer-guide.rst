..
    Copyright 2023 Lawrence Livermore National Security, LLC and other
    Benchpark Project Developers. See the top-level COPYRIGHT file for details.

    SPDX-License-Identifier: Apache-2.0

####################
 CI Developer Guide
####################

This guide is intended for people who want to modify the GitHub/Gitlab CI for benchpark

********
 GitLab
********

The Benchpark GitLab tests run on LC systems as a part of the
``https://lc.llnl.gov/gitlab``. The goal is to build and run the benchmarks on systems
with different programming models, as well as test the functionality of the benchpark
library. GitLab configuration files are located under the ``.gitlab`` folder and
specified by the ``.gitlab-ci.yml`` configuration file:

::

    .gitlab-ci.yml
    .gitlab/
       bin/
       tests/
       utils/

1. ``.gitlab-ci.yml`` defines project-wide variables, the job stage pipeline, and
   different sets of tests (e.g. nightly, daily). This file also includes some
   pre-defined utility functions from the `LLNL/radiuss-shared-ci project
   <https://github.com/LLNL/radiuss-shared-ci>`_.
2. ``.gitlab/bin/`` stores "binaries" that are used during CI execution.

.. figure:: _static/images/shared-nonshared.png
    :align: left
    :alt: Slide Preview

    Fig. 1: Running experiments using a "non-shared" strategy (A) versus a shared
    allocation strategy (B).

3. ``.gitlab/tests/`` Define the different types of tests. Add a benchmark to a given
   test by adding to the ``BENCHMARK`` list variable for the appropriate ``HOST`` and
   ``VARIANT``. Add tests for a system by defining a new group to the list defined under
   the appropriate ``parallel:matrix:``. The ``HOST`` must have existing runners on the
   ``https://lc.llnl.gov/gitlab`` (managed by admins) in order to actually execute. All
   available LC instance runners can be found `here
   <https://lc.llnl.gov/gitlab/benchpark/benchpark/-/settings/ci_cd#js-runners-settings>`_.

   a. Nightly tests (``nightly.yml``) defines all of the tests that run nightly. All of
      the tests for all experiments and systems are defined in this file. Tests are ran
      sequentially on a given system, but are parallelized across the systems
      (non-shared Figure 1A). The main goal for the nightly tests is to test all
      available programming models for as many of the benchmarks in benchpark as
      possible, which we post the successes/failures on the develop branch to our `CDash
      dashboard <https://my.cdash.org/index.php?project=Benchpark>`_. An experiment
      failing on the dashboard should indicate that this experiment should also fail if
      you try building and running yourself.
   b. Daily tests are split into multiple categories

      i. Non-shared tests (non-shared Figure 1A) ``non_shared.yml`` operate the same way
         as the nightly tests and run sequentially.
      ii. Shared Flux tests (shared Figure 1B) ``shared_flux_clusters.yml`` has all of
          the tests that we execute on clusters running system-wide flux. The testing
          strategy allocates a single node and then submits all of the tests to that
          single node. This strategy avoids the time spent waiting for an allocation
          between tests.
      iii. Shared Slurm tests (shared Figure 1B) ``shared_slurm_clusters.yml`` has all
           of the tests that we execute on clusters running system-wide flux. The
           strategy for these clusters is similar to the flux clusters, but first
           involves starting flux on the allocated node, which is necessary since
           testing the benchpark workflow involves submitting a job within a job step in
           this case, which is not possible using slurm.
      iv. Shared test jobs and shared resource jobs use different rules from
          ``rules.yml``. The test jobs use ``run_test_rules``, which watch benchmark and
          system paths through the ``BENCHMARK`` and ``ARCHCONFIG`` variables. The
          resource allocation and release jobs use host-specific ``resource_rules_*``
          entries, each with an explicit watch list for the benchmarks that run on that
          host. When adding a benchmark to a shared Flux or shared Slurm host, update
          the matching ``resource_rules_*`` list so changes to that benchmark create the
          allocate, test, and release jobs for that host. For example, if a shared host
          runs kripke, its ``resource_rules_*`` entry should include
          ``'**/kripke/**/*'``.

4. ``.gitlab/utils/`` contains various utility functions for:

   a. Checking machine status ``machine_checks.yml``
   b. Cancelling jobs ``job-control/cancel-flux.sh`` and ``job-control/cancel-slurm.sh``
   c. Defining common rules ``rules.yml``
   d. A reproducible script for executing an experiment in benchpark
      ``job-control/run-experiment.sh``
   e. Reporting GitLab status to GitHub PRs ``status.yml``.
   f. Fetching artifacts from previous jobs and pipelines ``fetch-job-artifact.sh``
   g. Collecting and comparing package versions and commits under ``githash-metadata/``
   h. Collecting performance data, writing and aggregating test metadata, rendering the
      status table, and publishing nightly results under ``performance/``.

CI Metadata Pipeline
====================

Each test job collects githash and Caliper data, then
``performance/write-test-metadata.sh`` combines the available results with the job
status in ``artifact-test-metadata/test_metadata.json``. The ``summarize`` stage runs
``performance/aggregate-test-metadata.sh`` to collect these per-job files into a
pipeline summary and per-host JSON files, then
``performance/generate_test_status_table.py`` renders the status table. For scheduled
pipelines, the ``publish-performance`` stage pushes the per-host files to the
``benchpark-performance`` repository. When that job pushes new metadata, the
``deploy-dashboard`` stage publishes the WARDEN Dash app with the Plotly Cloud CLI so
the dashboard loads the newly published performance data.

Performance collection currently queries ``Avg time/rank`` for the ``main`` region and
marks values more than 5 percent above the baseline as regressions. Test jobs use
``develop`` as ``BASELINE_REF`` and look for an earlier job with the same normalized
GitLab job name. A new or renamed matrix entry may therefore have no baseline. Missing
githash, performance, or baseline data is recorded as unavailable and should not prevent
the current test metadata from being written.

The publishing job requires ``BENCHPARK_PERF_DEPLOY_TOKEN`` to contain, or point to a
file containing, the SSH private key for ``benchpark-performance``.
``BENCHPARK_PERF_REPO_URL`` indicates the destination repository. The dashboard update
job publishes with the Plotly Cloud CLI. Set ``PLOTLY_API_KEY`` or
``PLOTLY_CLOUD_API_KEY`` to a Plotly Cloud API key. The job clones WARDEN from
``WARDEN_REPO_URL``, which defaults to ``https://github.com/llnl/warden.git`` for the
dashboard source. It installs and runs ``warden_init_or_update`` from
``WARDEN_INIT_OR_UPDATE_PACKAGE_URL``, which defaults to
``https://github.com/sandialabs/warden.git``. It then runs
``scripts/build_plotly_cloud_files.py --output plotly-cloud-files-v3`` and publishes
that generated upload directory. Override those WARDEN commands with
``WARDEN_INIT_OR_UPDATE_CMD``, ``WARDEN_INIT_OR_UPDATE_PACKAGE_URL``,
``WARDEN_INIT_OR_UPDATE_PACKAGE_REF``, ``WARDEN_PLOTLY_CLOUD_BUILD_SCRIPT``, and
``WARDEN_PLOTLY_CLOUD_OUTPUT_DIR`` only if WARDEN changes its interface. Set
``WARDEN_REF`` to pin a branch, tag, or commit. ``WARDEN_CHECKOUT_PATH`` can override
cloning and point to an already available WARDEN checkout; ``PLOTLY_CLOUD_APP_PATH`` is
also accepted as a legacy checkout-path override. A committed ``plotly-cloud.toml``
updates the existing app in place. If the generated app directory does not provide
``plotly-cloud.toml`` and ``PLOTLY_CLOUD_APP_CONFIG`` is not set, also set
``PLOTLY_CLOUD_APP_NAME``. Optional variables include ``PLOTLY_CLOUD_APP_CONFIG`` and
``PLOTLY_CLOUD_TEAM``. The job publishes with ``REACT_VERSION=19.2.4`` by default
because Dash Mantine Components 3 requires React 19. Override this with
``PLOTLY_CLOUD_REACT_VERSION`` only if the WARDEN app dependencies change. Before
publishing, the job stages a temporary copy of the WARDEN app and pins that staged
``requirements.txt`` to ``dash==4.5.0`` and
``dash-mantine-components==3.0.0``. Override those pins with
``PLOTLY_CLOUD_DASH_REQUIREMENT_PIN`` and ``PLOTLY_CLOUD_DMC_REQUIREMENT_PIN`` only
when upgrading the dashboard dependency stack. The live Plotly Cloud app must also
have the runtime environment variable ``REACT_VERSION=19.2.4`` so Dash serves React 19
in the browser. The GitLab job activates the shared Benchpark virtual environment and
installs ``dash[cloud]`` there only when ``plotly app publish`` is not already
available.

When adding a monitored benchmark, update its test matrix and matching
``resource_rules_*`` entry.

::

    python .gitlab/utils/performance/generate_test_status_table.py test_metadata_summary.json

For missing results, first check for Caliper files under the generated workspace, the
expanded current and baseline job names, the preceding ``after_script`` commands, and
the artifact-retention status of the baseline job.

********
 GitHub
********

Although the GitLab tests cover the most critical step (building and running the
benchmarks across multiple LC systems) they do not test all of the benchmarks/systems or
library functionality in benchpark. The GitHub tests use the GitHub virtual machine
runners to test mostly python functionality, which is platform independent. The
following is a description of the different types of GitHub testing:

run.yml
=======

Dryruns
-------

Dryruns can be thought of similarly to the GitLab tests, but only involve testing up to
the ``ramble workspace setup`` step with the ``--dry-run`` flag, which sets up the
ramble workspace, but does not build the benchmark. The dryruns are automatically
enumerated using the output from the ``benchpark list`` command, which is used to list
experiments for all programming models and scaling options, as well as enumerating the
modifiers. For each programming model that a benchmark implements, a dryrun will be
executed on every system in benchpark that contains that programming model in
``self.programming_models``.

- ``.github/utils/dryruns.py`` contains the main script that enumerates all of the
  dryruns cases, and executes them in a ``subprocess`` call.
- ``.github/utils/dryrun.sh`` executes a single dryrun, provided a ``benchmark_spec``
  and ``system_spec``.
- ``.github/workflows/run.yml`` defines the ``dryrunexperiments`` job, that will be
  executed by a GitHub runner. Runs are separated by programming model, scaling type,
  and modifiers, and are executed in parallel.

Dryruns are mainly for verifying that a given experiment/system is able to be
initialized based on the programming models and scaling types have been included in the
experiment class. Simple errors such as syntax errors will be caught by the linter
instead. While much of the testing covered by dryruns is likely redundant, they are
relatively inexpensive to run.

Saxpy
-----

There is a singular job that builds and runs the ``saxpy`` experiment on a GitHub
virtual machine runner. This step additionally tests ramble workspace analyze & archive,
uploading the binary as a CI cache, and the benchpark functionality to run a pre-built
binary (reusing the spack-built binary).

Pytest
------

The Pytest unit tests are designed to cover as many different cases of the benchpark
library as possible, useful for checking Python object properties that cannot be checked
from the command line. Additionally, we can easily check that certain errors are raised
under specific conditions to ensure our error checking is working properly. Notice that
our Pytest coverage is not comprehensive on its own, since we have other testing, i.e.
GitLab and GitHub (dryruns), that covers many cases.

style.yml - Lint
================

The linter step checks:

- Check Python code formatting using ``ruff format``
      - Fix formatting errors using ``ruff format dir/filename.py`` or
            ``ruff format .`` (in source code dir).
- Check spelling using ``codespell``
      - Fix the spelling errors manually.
- ``ruff check`` for import sorting and Python style enforcement
      - Fix supported lint errors using ``ruff check --fix .`` and fix the
            remaining errors manually.
- ``yamlfix`` for formatting ``.yaml``/``.yml`` files
      - Fix yaml linter errors using ``yamlfix dir.filename.yaml``
- ``docstrfmt`` for formatting ``.rst`` files
      - Fix docs linter errors using ``docstrfmt -p
        .github/workflows/requirements/docstrfmt.toml docs/``

Code Coverage
=============

`Code coverage <https://about.codecov.io/>`_ measures the amount of lines that are
"covered" by a given test, i.e. if a line was executed it counts as coverage. Code
coverage should automatically report on all open pull requests.

Coverage jobs use Python 3.13 and install ``requirements/coverage.txt`` in addition to
the shared requirements. These tools are separate from user requirements so their Python
minimum does not affect Benchpark installations.

It is possible to run coverage for any test that uses ``bin/benchpark`` by providing
``BENCHPARK_RUN_COVERAGE=[YOUR_DIRNAME]`` and add an upload step which takes the
following form.:

::

    - name: Upload coverage to Codecov
       uses: codecov/codecov-action@v4
       with:
          token: ${{ secrets.BENCHPARK_CODECOV_TOKEN }}
          directory: ./coverage-data-$BENCHPARK_RUN_COVERAGE
          flags: dryrunexperiments-$BENCHPARK_RUN_COVERAGE
          verbose: true
          fail_ci_if_error: true

Additionally, for each upload step added, ``after_n_builds`` in ``codecov.yml`` needs to
be incremented by 1.

*******
 CDash
*******

The successes/failures of our nightly GitLab tests are posted to our CDash dashboard
`CDash dashboard <https://my.cdash.org/index.php?project=Benchpark>`_. Daily and PR jobs
still run through CTest, but they do not submit results to CDash.

The following files are related to CDash:

1. ``CTestGitlab.cmake`` configures CTest variables, the dashboard names, runs the
   tests, and submits the results for nightly jobs.
2. ``CTestConfig.cmake`` sets the cdash token and configuration variables.
3. ``CMakeLists.txt`` enables CTest and adds the gitlab test.
4. ``.gitlab/utils/status.yml`` Contains the logic to run CTest after a test completes
   and upload the status to the Benchpark CDash dashboard.
