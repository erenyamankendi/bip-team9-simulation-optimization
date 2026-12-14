"""
Main script. Runs one complete PPO training run: build environment ->
train -> save -> prepare Excel/CSV -> show plots.

For a normal parameter, seed, or buffer-range change, ONLY config.py
needs to be touched - this script stays unchanged.
"""

import os
from datetime import datetime

from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

import config
from callbacks import EarlyStoppingAndBestSolutionCallback
from plant_sim_env import PlantSimEnv
from excel_utils import write_excel_sheet
from csv_utils import prepare_csv_for_excel, read_csv_as_dataframe
from plotting import create_plots


def build_paths():
    current_date = datetime.now().strftime("%Y%m%d")

    ausgabe_ordner = config.BASE_FOLDER / f"Results_{current_date}_{config.reward_typ}"
    ausgabe_ordner.mkdir(parents=True, exist_ok=True)

    excel_dateiname = ausgabe_ordner / f"PPO_Results_{config.reward_typ}.xlsx"

    run_idx = 1
    while (
        (ausgabe_ordner / f"ppo_plantsim_{current_date}_{config.reward_typ}_seed{config.CURRENT_SEED}_run{run_idx}.zip").exists()
        or
        (ausgabe_ordner / f"ppo_log_{current_date}_{config.reward_typ}_seed{config.CURRENT_SEED}_run{run_idx}.monitor.csv").exists()
    ):
        run_idx += 1

    dateiname_model = f"ppo_plantsim_{current_date}_{config.reward_typ}_seed{config.CURRENT_SEED}_run{run_idx}"
    dateiname_log = f"ppo_log_{current_date}_{config.reward_typ}_seed{config.CURRENT_SEED}_run{run_idx}"

    voll_pfad_model = ausgabe_ordner / dateiname_model
    voll_pfad_log = ausgabe_ordner / dateiname_log
    voll_pfad_norm = ausgabe_ordner / f"vec_normalize_{dateiname_model}.pkl"
    echter_csv_pfad = f"{voll_pfad_log}.monitor.csv"

    return {
        "ausgabe_ordner": ausgabe_ordner,
        "excel_dateiname": excel_dateiname,
        "voll_pfad_model": voll_pfad_model,
        "voll_pfad_log": voll_pfad_log,
        "voll_pfad_norm": voll_pfad_norm,
        "echter_csv_pfad": echter_csv_pfad,
    }


def build_environment():
    base_env = PlantSimEnv(
        reward_typ=config.reward_typ,
        reward_mode=config.REWARD_MODE,
        n_steps=config.N_STEPS,
        batch_size=config.BATCH_SIZE,
        check_freq=config.CHECK_FREQ,
        patience=config.PATIENCE,
        min_delta=config.MIN_DELTA,
        faktor_wip=config.FAKTOR_WIP,
        faktor_ausbringung=config.FAKTOR_AUSBRINGUNG,
        buffers=config.BUFFERS,
        lot_size_enabled=config.LOT_SIZE_ENABLED,
        lot_size_min=config.LOT_SIZE_MIN,
        lot_size_max=config.LOT_SIZE_MAX,
        lot_size_step=config.LOT_SIZE_STEP,
        simulation_seed=config.SIMULATION_SEED,
    )
    return base_env


def main():
    paths = build_paths()
    print(f"=== Starting seed {config.CURRENT_SEED} | Model: {paths['voll_pfad_model'].name} ===")
    print(f"Active buffers: {[b['name'] for b in config.BUFFERS]}"
        f"{' + lot_size' if config.LOT_SIZE_ENABLED else ''}")
    print(f"Reward mode: {config.REWARD_MODE}")

    base_env = build_environment()

    cleanup_env = base_env
    try:
        # info_keywords must include every key PlantSimEnv.step() puts into
        # its info dict - the fixed ones plus one per active buffer (+ lot
        # size). Built dynamically here so it always matches config.BUFFERS.
        action_keys = tuple(b["name"] for b in config.BUFFERS)
        if config.LOT_SIZE_ENABLED:
            action_keys += ("lot_size",)

        monitored_env = Monitor(
            base_env,
            filename=str(paths["voll_pfad_log"]),
            info_keywords=(
                "reward_typ", "reward_mode", "faktor_wip", "faktor_ausbringung",
                "n_steps", "batch_size", "check_freq", "patience", "min_delta",
                "parts_per_hour", "wip", "PS_seed",
            ) + action_keys,
        )

        cleanup_env = monitored_env
        vec_env = DummyVecEnv([lambda: monitored_env])

        cleanup_env = vec_env
        env = VecNormalize(
            vec_env,
            norm_obs=config.VECNORM_NORM_OBS,
            norm_reward=config.VECNORM_NORM_REWARD,
            clip_obs=config.VECNORM_CLIP_OBS,
        )

        cleanup_env = env

        model = PPO(
            "MlpPolicy",
            env,
            verbose=0,
            learning_rate=config.LEARNING_RATE,
            n_steps=config.N_STEPS,
            batch_size=config.BATCH_SIZE,
            n_epochs=config.N_EPOCHS,
            ent_coef=config.ENT_COEF,
            seed=config.CURRENT_SEED,
            tensorboard_log=str(config.TENSORBOARD_FOLDER),
        )

        stopping_callback = EarlyStoppingAndBestSolutionCallback(
            check_freq=config.CHECK_FREQ,
            patience_episodes=config.PATIENCE,
            min_delta=config.MIN_DELTA,
            early_stopping_enabled=config.EARLY_STOPPING_ENABLED,
            required_consecutive_fails=config.REQUIRED_CONSECUTIVE_FAILS,
        )

        print(50*"=")
        print(f"Starting RL training ...")
        print(50*"=")
        model.learn(
            total_timesteps=config.TOTAL_TIMESTEPS,
            callback=stopping_callback,
            tb_log_name=f"{config.reward_typ}_seed_{config.CURRENT_SEED}",
            progress_bar=True,
        )

        model.save(paths["voll_pfad_model"])
        env.save(paths["voll_pfad_norm"])
        print(f"Model and normalization statistics saved for seed {config.CURRENT_SEED}.")
    finally:
        cleanup_env.close()

    print("Preparing CSV file for Excel...")
    if not prepare_csv_for_excel(paths["echter_csv_pfad"]):
        print(f"=== Seed {config.CURRENT_SEED} fully completed (no CSV data) ===")
        return

    print(f"CSV for seed {config.CURRENT_SEED} successfully processed.")
    df_excel = read_csv_as_dataframe(paths["echter_csv_pfad"])
    sheet_name = f"Seed_{config.CURRENT_SEED}"

    print("Writing Excel sheet...")
    try:
        write_excel_sheet(
            paths["excel_dateiname"], sheet_name, df_excel,
            buffers=config.BUFFERS, lot_size_enabled=config.LOT_SIZE_ENABLED,
        )
        print(f"Excel file updated: {os.path.abspath(paths['excel_dateiname'])}")
    except PermissionError:
        import pandas as pd
        ausweich = os.path.join(
            paths["ausgabe_ordner"],
            f"PPO_Results_{config.reward_typ}_seed{config.CURRENT_SEED}_{datetime.now().strftime('%H%M%S')}.xlsx",
        )
        print(f"Excel file was locked (still open in Excel?). Saving to: {ausweich}")
        with pd.ExcelWriter(ausweich, engine="openpyxl") as writer:
            df_excel.to_excel(writer, sheet_name=sheet_name, index=False)
        print(f"Saved to: {os.path.abspath(ausweich)}")

    print(f"=== Seed {config.CURRENT_SEED} fully completed ===")

    if config.ENABLE_PLOTS:
        create_plots(df_excel, buffers=config.BUFFERS, lot_size_enabled=config.LOT_SIZE_ENABLED)
    else:
        print("ENABLE_PLOTS is False - skipping plots.")


if __name__ == "__main__":
    main()