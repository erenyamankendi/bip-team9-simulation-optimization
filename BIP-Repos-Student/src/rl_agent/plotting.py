"""
Pure visualization/analysis - runs once at the very end, has no effect
on training or on the saved model.

KEY DIFFERENCE vs. the original single-file script: Plot 3 (the buffer
scatter map) only makes sense as a simple 2D plot when EXACTLY 2
buffers are active (config.BUFFERS has 2 entries, lot size disabled).
With more action dimensions (Stage 2: B5, B6, lot_size), a flat 2D
scatter can no longer represent the full action space - Plot 3 is
skipped in that case with an explanatory message instead of producing
a misleading plot.
"""

import matplotlib.pyplot as plt


def create_plots(df_excel, buffers, lot_size_enabled):
    idx_max = df_excel["Reward"].idxmax()
    best_lauf = df_excel.loc[idx_max]
    opt_reward = best_lauf["Reward"]

    # --- PLOT 1: reward over training runs ---
    plt.figure(1, figsize=(10, 5))
    plt.plot(df_excel["Lauf_Nr"], df_excel["Reward"], label="Reward")
    plt.plot(best_lauf["Lauf_Nr"], opt_reward, "ro", markersize=8)
    plt.annotate(f"Max: {opt_reward:.2f}", (best_lauf["Lauf_Nr"], opt_reward),
                 xytext=(10, 0), textcoords="offset points")
    plt.title("Reward over runs")
    plt.grid(True)
    plt.xlabel("Run number")
    plt.ylabel("Reward")
    plt.legend()

    # --- PLOT 2: WIP & output over training runs ---
    fig, ax1 = plt.subplots(figsize=(10, 5), num=2)

    line1, = ax1.plot(df_excel["Lauf_Nr"], df_excel["wip"], color="tab:blue", label="WIP")
    ax1.plot(best_lauf["Lauf_Nr"], best_lauf["wip"], "ro")
    ax1.annotate("Optimum_WIP", (best_lauf["Lauf_Nr"], best_lauf["wip"]))

    ax2 = ax1.twinx()
    line2, = ax2.plot(df_excel["Lauf_Nr"], df_excel["parts_per_hour"], color="tab:red", label="Output")
    ax2.plot(best_lauf["Lauf_Nr"], best_lauf["parts_per_hour"], "ro")
    ax2.annotate("Optimum_Output", (best_lauf["Lauf_Nr"], best_lauf["parts_per_hour"]))

    plt.legend([line1, line2], [line1.get_label(), line2.get_label()], loc="lower right")

    plt.title("WIP and output")
    plt.grid(True)
    ax1.set_xlabel("Run number")
    ax1.set_ylabel("WIP")
    ax2.set_ylabel("Output")

    # --- PLOT 3: scatter map of reward across buffer combinations ---
    # Only meaningful with exactly 2 action dimensions (2 buffers, no
    # lot size) - otherwise a flat 2D map can't represent the full
    # action space.
    action_dim_count = len(buffers) + (1 if lot_size_enabled else 0)
    if action_dim_count == 2 and not lot_size_enabled:
        b1_name, b2_name = buffers[0]["name"], buffers[1]["name"]
        opt_b1, opt_b2 = best_lauf[b1_name], best_lauf[b2_name]
        opt_label = f"Optimum (R={opt_reward:.2f})\n{b1_name}={opt_b1}, {b2_name}={opt_b2}"

        plt.figure(3, figsize=(8, 6))
        sc = plt.scatter(df_excel[b1_name], df_excel[b2_name], c=df_excel["Reward"], cmap="viridis")
        plt.colorbar(sc, label="Reward")
        plt.plot(opt_b1, opt_b2, "rx", markersize=12, markeredgewidth=3, label="Optimum")
        plt.text(opt_b1 + 0.5, opt_b2 + 0.5, opt_label, fontsize=9, fontweight="bold", color="red")

        plt.xlabel(f"{b1_name} size")
        plt.ylabel(f"{b2_name} size")
        plt.title("Reward map (optimum marked)")
    else:
        print(
            f"Note: {action_dim_count} action dimensions active - skipping the 2D buffer "
            f"scatter map (Plot 3), since a flat 2D plot can't represent more than 2 "
            f"dimensions. Consider a parallel-coordinates plot or pairwise 2D slices instead."
        )

    plt.show()