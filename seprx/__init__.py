"""SepRx - research code for the SEPSIS-λ concept.

Two questions about a patient with infection:
  * WHEN will compensation fail (septic shock)?  -> active probing of resilience (patch)
  * WHICH immune endotype is present?            -> functional endotyping (ImmunoChip)

Sub-packages
------------
physio     forward models: systemic fold dynamics, microvascular O2 kinetics, NIRS optics,
           oscillometric cuff signal, virtual patients
signal     VOT (vascular occlusion test) segmentation, mechanistic fitting, quality control
ews        early-warning theory: passive indicators, Fisher information (passive vs active),
           Bayesian square-root tipping forecaster, CUSUM alarm budget, adaptive probing
koopman    DMD / Hankel-DMD / DMD with control, optimal SVD hard threshold
conformal  split / APS / Mondrian conformal prediction (classification + regression)
endotype   synthetic immune cohort, TNF kinetics + E-AB sensor model, classical classifier
ml         (PyTorch) latent neural SDE with control, Set Transformer, contrastive encoder
filtering  particle filter
pipeline   closed loop: patch -> alarm -> chip -> doctor screen

NOT A MEDICAL DEVICE. Research and education only.
"""

__version__ = "0.5.0"
