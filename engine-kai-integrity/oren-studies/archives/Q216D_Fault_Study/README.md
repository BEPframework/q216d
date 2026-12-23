# Q216D arithmetic fault detection and encrypted checkpoints

Research record for Nicolas B. Quiroz, MD | December 14, 2026

## Decision

Keep the original 108-bit snapshot for exact comparison when a trusted copy is available. This arithmetic hierarchy adds no detection coverage beyond one modular check. For encrypted checkpoints the clearest engineering priority is protecting the latest accepted sequence number against rollback. Neither experiment demonstrates stronger encryption.

## What was tested

The local September prototype uses the SHA-256 digest of the encoded snapshot as HKDF salt and binds an application context to AES-256-GCM. All 1,507 original assertions passed on a working copy. The new comparison uses an independent AES-256-GCM key and includes the same encoded state and context directly as authenticated associated data. Both arms use fresh random keys and random 96-bit nonces. No keys were saved.

I chose a concrete arithmetic model for this study. A thruster is the unsigned 108-bit switch word in the prototype. Its 12 rows each have nine switches. The grid test keeps one parity bit per row and column. The complementary control holds the opposite pole of each bit. Each check assumes its reference is intact and compares a changed data word against that reference. Coordinated changes to the reference or checker are outside this experiment. The original prototype stores one bit per pair. Storing a second pole is an experimental addition.

The two CM values for discriminants -7 and -8 give a difference B = 8000 - (-3375) = 11375 = 5³ × 7 × 13. For level i, store the three remainders of x modulo 5^(3i), 7^i and 13^i. This defines a nested arithmetic partition inspired by the proposed fractal interpretation. It does not implement the full Q216D dynamics, a general Gross–Zagier algorithm or a fractal cipher. The classical coprime fundamental discriminant example is described in [MIT's singular moduli problem set](https://math.mit.edu/classes/18.783/2023/ProblemSet11.pdf).

## Exact result

For any two integers x and y, equality at level k implies equality at all lower levels because each smaller prime power divides its larger counterpart. The three largest powers are pairwise coprime. By the Chinese remainder theorem, equality at every level through k is therefore equivalent to B^k dividing x−y. One remainder x mod B^k preserves the entire hierarchy and can regenerate any level. This proves identical detection for this decision rule on all integer pairs.

For unsigned 108-bit words, B^8 < 2^108 < B^9. Zero and B^8 are distinct valid words indistinguishable through level eight. At level nine no two distinct words can agree because their difference has magnitude less than B^9. Levels 10 through 12 cannot add discrimination. This threshold depends on the chosen moduli and input width. Lossless storage of arbitrary 108-bit words still requires at least 108 bits.

## Results

The same 24,222 changed words and 1,000 unchanged controls went to every method. All unchanged controls passed. Counts below are **missed changes**. The deliberately constructed arithmetic steps and grid rectangles expose specific weaknesses. Pooling them as an estimate of real-world failure probability would be misleading.

| Change | Cases | Parity | Grid | CRC32 | Prime 27 | CM level 2 | CM level 8 | CM level 9 or 12 | Copy or complement |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Single bit | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Two bits | 5,778 | 5,778 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Four corners of a rectangle | 2,376 | 2,376 | 2,376 | 0 | 0 | 0 | 0 | 0 | 0 |
| Contiguous flips of length 1 to 32 | 2,960 | 1,472 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Random nonzero XOR | 10,000 | 4,931 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Add B² | 1,000 | 488 | 0 | 0 | 0 | 1,000 | 0 | 0 | 0 |
| Add B⁸ | 1,000 | 472 | 0 | 0 | 0 | 1,000 | 1,000 | 0 | 0 |
| Add 134217689 | 1,000 | 489 | 1 | 0 | 1,000 | 0 | 0 | 0 | 0 |

Each mask location was exercised once against a seeded random word. This exhausts the listed mask positions, not all possible starting words. The arithmetic steps use starting words that avoid overflow. CRC32 is an error check and provides no authentication guarantee. The copy control checks stored data only. It does not duplicate an independent arithmetic computation.

## Cost

| Encoding | Packed reference bits | Median ns per encoding |
|---|---:|---:|
| Ordinary copy | 108 | 88.0 |
| Complement | 108 | 92.5 |
| CRC32 | 32 | 160.4 |
| Ordinary 27-bit prime residue | 27 | 71.3 |
| CM two levels, packed as one residue | 27 | 163.9 |
| CM two levels, all fields | 42 | 1,345.6 |
| CM twelve levels, all fields | 1,066 | 5,218.1 |
| CM twelve levels, one fixed-width residue | 162 | 159.4 |

Bit counts sum mathematical field widths, excluding Python object overhead. The 162-bit field uses the modulus width. Its actual values fit in 108 bits because the input is smaller than the modulus. Timings are local Python function calls over seven batches of 1,000 inputs. Copy returns an integer reference. Neither memory bandwidth nor independent recomputation is measured. Precomputing powers could speed up this implementation without changing the equivalence proof. See cost.csv for every arm.

## Checkpoint acceptance

Each arm processed 1,000 distinct in-order checkpoints. Each trial reused the exact valid packet for the replay and restored-counter cases.

| Accepted out of 1,000 | Original adapter | Direct associated data |
|---|---:|---:|
| Fresh | 1,000 | 1,000 |
| Wrong snapshot | 0 | 0 |
| Modified tag | 0 | 0 |
| Immediate replay without sequence enforcement | 1,000 | 1,000 |
| Fresh with strict sequence enforcement | 1,000 | 1,000 |
| Immediate replay with enforcement | 0 | 0 |
| Replay with the earlier counter restored | 1,000 | 1,000 |

The test simulates counter restoration in memory. It does not implement durable storage, concurrent writers or crash recovery. A strict next-number rule requires in-order delivery. For a live application, keep the latest accepted epoch and sequence in an independently protected record. Bind session and sequence into authenticated context and atomically advance the record with the accepted operation. An old snapshot plus an old counter cannot independently establish freshness. Reopening an archived checkpoint can be desirable. Replay enforcement applies when accepting a checkpoint as current or applying an operation twice.

## Gross lattice check

For the Hurwitz order, 2x minus its reduced trace has three imaginary integer coordinates of equal parity. Integer quaternion coordinates yield all-even triples and half-integer coordinates yield all-odd triples. Exhaustive enumeration through squared norm 16 gives 8 vectors at norm 3, 6 at 4 and 12 at 8. The cube from −4 to 4 contains every vector in this range. This confirms the small lattice example. The lattice itself was not used to secure the checkpoint. See [Voight, Quaternion Algebras, chapter 11](https://jvoight.github.io/quat-book.pdf).

## Reproduction

Use Python 3.10 or newer with cryptography (49.0.0 in this run). From the original directory run `python test_prototype.py`. From the package root run `python study.py`. Source hash and original test counts are in original/results.json. Fault seed is 20261214. Keys, nonces and timings vary. The included CSV files and summary.json give the recorded outputs. The study leaves the source ZIP in Downloads unchanged.
