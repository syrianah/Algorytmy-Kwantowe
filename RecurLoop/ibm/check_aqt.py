"""Runs the circuits on the noisy offline simulator of AQT trapped-ion computers.

PCSS recommends this simulator for testing circuits before running them on
PIAST-Q, a 20-qubit AQT trapped-ion computer in Poznan. Every pair of ions can
be entangled directly, and the native gates are RZ, R and RXX. The noise model
of the simulator is simple: depolarizing error 0.3% on R and 1% on RXX, with no
measurement error or decoherence.

PIAST-Q measures all qubits once at the end, so the dynamic `teleportation`
circuit, with measurements and conditions in the middle, is skipped. The
simulator takes at most 2000 shots per run, so 4000 shots are two runs.

Usage, from the ibm directory, after generating the .qasm files:
  python3 check_aqt.py
  python3 check_aqt.py --set grover
"""

import argparse
import warnings

from qiskit import transpile
from qiskit_aqt_provider import AQTProvider
from qiskit_aqt_provider.primitives import AQTSampler

from common import CHSH, SETS, chsh_s, load, score

warnings.filterwarnings("ignore")
SHOTS_PER_RUN = 2000
DYNAMIC = {"teleportation"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--set", choices=SETS, default="all", help="which circuits to check")
    parser.add_argument("--runs", type=int, default=2, help=f"runs of {SHOTS_PER_RUN} shots per circuit")
    args = parser.parse_args()

    backend = AQTProvider().offline.noisy()
    sampler = AQTSampler(backend=backend)
    print(f"{'circuit':24s} {'success':>8s} {'RXX':>5s} {'operations':>11s}")
    fractions = {}
    for name in SETS[args.set]:
        if name in DYNAMIC:
            print(f"{name:24s}   skipped: PIAST-Q has no mid-circuit measurement")
            continue
        circuit = load(name)
        native = transpile(circuit, backend, optimization_level=3, seed_transpiler=11)
        ops = native.count_ops()
        gates = sum(n for g, n in ops.items() if g in ("rz", "r", "rxx"))
        runs = [sampler.run([circuit], shots=SHOTS_PER_RUN).result()[0] for _ in range(args.runs)]
        success = sum(score(name, r.data, SHOTS_PER_RUN) for r in runs) / args.runs
        fractions[name] = success
        print(f"{name:24s} {success * 100:7.1f}% {ops.get('rxx', 0):5d} {gates:11d}")
    if all(n in fractions for n in CHSH):
        print(f"{'CHSH: S':24s} {chsh_s([fractions[n] for n in CHSH]):8.3f}")


if __name__ == "__main__":
    main()
