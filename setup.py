# -*- coding: utf-8 -*-
from __future__ import print_function

import os
import pathlib
import subprocess
import sys
from collections import defaultdict

import numpy
from Cython.Build import cythonize
from setuptools import Extension, setup

setup_requires = ["numpy"]
install_requires = [
    "filelock",
    "mock",
    "numpy",
    "Cython>=3.2.3",
]


def pkgconfig(flag):
    # Equivalent in Python 2.7 (but not 2.6):
    # subprocess.check_output(['pkg-config', flag] + pcl_libs).split()
    p = subprocess.Popen(["pkg-config", flag] + pcl_libs, stdout=subprocess.PIPE)
    stdout, _ = p.communicate()
    # Assume no evil spaces in filenames; unsure how pkg-config would
    # handle those, anyway.
    # decode() is required in Python 3. TODO how do know the encoding?
    return stdout.decode().split()


## Trimmed to Linux-only

# Try to find PCL. XXX we should only do this when trying to build or install.
PCL_SUPPORTED = ["1.15"]  # in order of preference

for pcl_version in PCL_SUPPORTED:
    print("Checking for PCL version %s..." % pcl_version)
    pcl_output = subprocess.check_output(["pkg-config", "--modversion", "pcl_common"])

    print("Found PCL version %s" % pcl_output.decode().strip())
    if pcl_output.decode().startswith(pcl_version):
        break
else:
    print("%s: error: cannot find PCL" % sys.argv[0], file=sys.stderr)
    sys.exit(1)

# Find build/link options for PCL using pkg-config.
# version 1.6
# pcl_libs = ["common", "features", "filters", "io", "kdtree", "octree",
#             "registration", "sample_consensus", "search", "segmentation",
#             "surface", "tracking", "visualization"]
# version 1.7
if pcl_version == "1.15":
    pcl_libs = [
        "common",
        "features",
        "filters",
        "geometry",
        "io",
        "kdtree",
        "keypoints",
        "octree",
        "recognition",
        "registration",
        "sample_consensus",
        "search",
        "segmentation",
        "surface",
    ]

pcl_libs = ["pcl_%s" % (lib) for lib in pcl_libs]

ext_args = defaultdict(list)
ext_args["include_dirs"].append(numpy.get_include())

for flag in pkgconfig("--cflags-only-I"):
    ext_args["include_dirs"].append(flag[2:])


for flag in pkgconfig("--cflags-only-other"):
    if flag.startswith("-D"):
        macro, value = flag[2:].split("=", 1)
        ext_args["define_macros"].append((macro, value))
    else:
        ext_args["extra_compile_args"].append(flag)


ext_args["extra_compile_args"].append("-std=c++20")
ext_args["library_dirs"].append("/usr/lib/x86_64-linux-gnu/")


package_include = pathlib.Path(__file__).parent.resolve() / "pcl"
ext_args["include_dirs"].append(package_include.as_posix())

print("Include dirs:", ext_args["include_dirs"])


if pcl_version == "1.15":
    module = [
        Extension(
            "pcl._pcl",
            ["pcl/_pcl.pyx", "pcl/minipcl.cpp", "pcl/ProjectInliers.cpp"],
            language="c++",
            define_macros=[("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION")],
            **ext_args,
        ),
    ]

else:
    print("no pcl install or pkg-config missed.")
    sys.exit(1)

listDlls = []
data_files = None

os.environ["C_INCLUDE_PATH"] = numpy.get_include()
setup(
    name="python-pcl-ramlab",
    description="RAMLAB fork of Python bindings for the Point Cloud Library (PCL). using Cython.",
    url="http://github.com/ramlabnl/python-pcl",
    version="0.4-dev",
    author="John Stowers",
    author_email="john.stowers@gmail.com",
    maintainer="Jakub Sikorski",
    maintainer_email="jakub@ramlab.nl",
    license="BSD",
    packages=[
        "pcl",
    ],
    classifiers=[
        "Programming Language :: Python :: 3.12",
    ],
    ext_modules=cythonize(module, include_path=ext_args["include_dirs"]),
    data_files=data_files,
    setup_requires=setup_requires,
    install_requires=install_requires,
)
