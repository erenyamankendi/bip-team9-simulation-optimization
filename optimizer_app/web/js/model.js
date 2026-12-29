// Numbers derived from the data. No DOM here.
export const NAMES = ['lot', 'b1', 'b2', 'b5', 'b6'];
export const LABELS = ['Lot', 'B1', 'B2', 'B5', 'B6'];

export const label = (setting) => `(${setting.join(', ')})`;
export const same = (a, b) => a.join() === b.join();

export function score(objective, pph, wip, weight = objective.output_weight) {
  return weight * pph / objective.max_pph - (1 - weight) * wip / objective.max_wip;
}

/** README-3 divides WIP by the capacity of the setting instead of the constant 348. */
export function readmeScore(objective, setting, pph, wip) {
  const capacity = 48 + setting[1] + setting[2] + setting[3] + setting[4] + 4 * setting[0];
  return objective.output_weight * pph / objective.max_pph - objective.wip_weight * wip / capacity;
}

const T95 = [NaN, 12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045];

export function summary(values) {
  if (!values.length) return { mean: NaN, sd: NaN, low: NaN, high: NaN };
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  if (values.length < 2) return { mean, sd: NaN, low: NaN, high: NaN };
  const sd = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / (values.length - 1));
  const half = T95[values.length - 1] * sd / Math.sqrt(values.length);
  return { mean, sd, low: mean - half, high: mean + half };
}

/** The search as a chart needs it: every run, and the mean of the current answer after each update. */
export function trace(job, objective) {
  const { budget, output_weight: weight } = job.request;
  const used = job.result?.runs_used ?? Math.min(job.runs.length, budget);
  const runs = [], answers = [], seen = new Map();
  let next = 0;
  job.runs.slice(0, used).forEach((row, index) => {
    const setting = row.slice(0, 5), key = setting.join();
    const value = score(objective, row[6], row[7], weight);
    const entry = seen.get(key) || { sum: 0, count: 0 };
    entry.sum += value; entry.count += 1;
    seen.set(key, entry);
    runs.push({ n: index + 1, score: value, label: label(setting) });
    while (next < job.recommendations.length && job.recommendations[next][0] <= index + 1) {
      const answer = seen.get(job.recommendations[next][1].join());
      if (answer) answers.push([index + 1, answer.sum / answer.count]);
      next += 1;
    }
  });
  return { runs, answers };
}

export function rule98(tested) {
  const limit = 0.98 * Math.max(...tested.map((r) => r.pph));
  const passing = tested.filter((r) => r.pph >= limit);
  const pick = passing.reduce((a, b) => (b.wip < a.wip ? b : a));
  return (row) => (row === pick ? 'pick' : row.pph >= limit ? 'yes' : 'no');
}
