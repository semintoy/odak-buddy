# Checks on the reported accuracy

Are the accuracies in this repo real, or inflated? These scripts check the live model **C2sn**
(13 measurements + time window, Random Forest). They only read
`veri_seti_olculer/odak_buddy_veri_seti.csv` and write nothing. Training files and saved models are not touched.

```
python test/leak_check.py    # ~2.5 min
python test/nested_cv.py     # ~5 min
```
Needs numpy, scipy and scikit-learn (`requirements.txt`).

## `leak_check.py`

| Check | Result |
|---|---|
| **Reproduce** her setup (dev people, 4-fold person-grouped CV) | 0.934, same as reported |
| **Label permutation** (segment labels shuffled within person for training, scored on true labels, 20 runs) | shuffled 0.238 mean / 0.387 max vs chance 0.324 → **no leak** |
| **Clean vs live-like windows** (see below) | 2 s: 0.934 → 0.924 · 5 s: 0.954 → 0.929 |
| **Wilcoxon** signed-rank, paired by person (n = 13), live-like | 1 s vs single +2.7 pts, p = 0.001 · **2 s vs 1 s +0.5 pts, p = 0.41** · 5 s vs 2 s p = 0.24 |

**Why "live-like":** setup time after each label change is not recorded and the end of each segment is
trimmed. So every label change in the data has a gap of at least 3.2 s, and the window resets on gaps > 1 s.
As a result, no evaluated window ever contains two labels. Live, windows do span label changes.
"Live-like" scores the same models on windows that are not reset at label changes. It is still an upper
bound, because the real transition period (person moving) is not in the data at all.

## `nested_cv.py`

The window size was chosen on the same people the accuracy is reported on. Nested CV (outer 4 × inner 3
person folds, 5 random person splits) picks the window using only the training people:

| | clean | live-like |
|---|---|---|
| best window, non-nested (optimistic) | 0.955 | 0.932 |
| nested (honest) | 0.948 | 0.926 |
| **selection optimism** | **+0.7 pts** | **+0.6 pts** |

That is a worst case: it picks by accuracy alone, while 2 s was actually chosen as an accuracy/delay
trade-off. Splitting the same people differently already moves the fixed 2 s model by about 1 point
(0.928–0.947), so 1-point differences between models are noise.

## Conclusion

- **Holds up:** no leak; the window choice inflated the score by less than 1 point; the windowed model
  really beats single-frame.
- **Optimistic:** about **92–93% on unseen people under live-like scoring** (95% CI across people
  about 0.89–0.96), not 93.4%. The 99.4% test score comes from 3 easy people.
- **Window size:** 2 s is not significantly better than 1 s under live-like scoring, and 1 s reacts faster
  (0.6 s vs 1.0 s average delay).
- **Not covered:** real transitions, Raspberry Pi camera position and speed, new people (live-like
  accuracy is 0.78–0.84 for 3 of the 13), acted vs natural behaviour, and label noise. Only a recording
  of real use can measure these.
