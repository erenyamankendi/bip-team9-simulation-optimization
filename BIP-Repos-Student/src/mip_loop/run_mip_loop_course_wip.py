"""Run the automatic MIP loop with the WIP normalization of README-3.

README-3 defines W = WIPMean / C with C = 48 + B1 + B2 + B5 + B6 + 4 x lot size.
The model Team9_Optimized.spp divides by the constant 348 instead. This script leaves the model and
the store of simulation results unchanged. It only recalculates W from the raw WIPMean.

Output folder: results/final_20261208/mip_course_wip
"""

import sys
sys.dont_write_bytecode = True

import run_mip_loop
import cached_evaluator
from config import PROJECT_ROOT

_model_result = cached_evaluator._result


def course_result(output, wip, setting, *, output_norm, wip_norm):
    places = 48 + sum(setting[1:]) + 4 * setting[0]
    return _model_result(output, wip, setting, output_norm=output_norm, wip_norm=wip / places)


if __name__ == "__main__":
    cached_evaluator._result = course_result
    run_mip_loop.RESULTS_DIR = PROJECT_ROOT / "results" / "final_20261208" / "mip_course_wip"
    run_mip_loop.main()
