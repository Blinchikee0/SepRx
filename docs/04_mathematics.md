# 04. The maths behind SepRx

Each section names the module where the formula is implemented and the test that checks it.

## 1. System model with a fold (`seprx/physio/systemic.py`)

State $z=(x,y)$, where $x$ is the compensation reserve and $y$ is a slow "vascular tone":

$$
dx = s\,[\,x - x^3 + \mu(t) + c\,(y-x)\,]\,dt + \sigma_x\,dW_1,\qquad
dy = s\,\gamma\,(x-y)\,dt + \sigma_y\,dW_2 .
$$

At equilibrium $y=x$, so the equilibria are the roots of $x-x^3+\mu=0$ for any $c,\gamma$. The Jacobian is

$$
J/s=\begin{pmatrix}1-3x^2-c & c\\ \gamma & -\gamma\end{pmatrix},\qquad \det(J/s)=\gamma\,(3x^2-1).
$$

The fold of the 2-D system is the same as in 1-D: $x_f=1/\sqrt3$, $\mu_c=-2/(3\sqrt3)\approx-0.385$.

Square-root law (Wissel 1984). Expand $f(x)=x-x^3+\mu$ around $x_f$: $f'(x_f)=0$, $f''(x_f)=-2\sqrt3$. The equilibrium
$x^*=x_f+\delta$ satisfies $(\mu-\mu_c)+\tfrac12 f''\delta^2=0$, so $\delta=\sqrt{(\mu-\mu_c)/\sqrt3}$. Since one
eigenvalue is small, $\lambda_1\approx\det J/\operatorname{tr}J$:

$$
\lambda_1 \approx -\,C\sqrt{\mu-\mu_c}\quad\Longrightarrow\quad \lambda_1^2 \propto (t_c-t)\ \text{ for } \mu(t)=\mu_0-rt .
$$

Test: `tests/test_physio.py::test_fold_location_and_sqrt_law` (the ratio $\lambda_1^2/(\mu-\mu_c)$ is constant to 5%).

## 2. Tissue oxygen balance during VOT (`seprx/physio/microvascular.py`)

$$
\frac{dS}{dt}=q(t)\,(S_a-S)-m .
$$

| Phase | $q(t)$ | Solution |
|---|---|---|
| rest | $q_0$ | $S_b=S_a-m/q_0$ |
| occlusion | $0$ | $S=S_b-m(t-t_{occ})$, linear desaturation with slope $-m$ |
| incomplete occlusion | $\epsilon q_0$ | exponential approach to $S_a-m/(\epsilon q_0)$, so the desaturation slows down |
| release | $q_0(1+h\,e^{-(t-t_r)/\tau_h})$ | see below (reactive hyperaemia) |

After release the equation is linear with a time-varying coefficient. With
$Q(t)=\int_0^t q = q_0\big[t+h\tau_h(1-e^{-t/\tau_h})\big]$ and $u=S-S_a$ we get $\dot u=-q u - m$, hence

$$
S(t)=S_a-(S_a-S_0)\,e^{-Q(t)}-m\,e^{-Q(t)}\!\int_0^t e^{Q(s)}ds .
$$

For numerical stability $\int e^{Q(s)}ds = e^{Q_{\max}}\int e^{Q(s)-Q_{\max}}ds$. The recovery rate is
$k_{rec}=q_0(1+h)$ (the initial reoxygenation rate constant), and $\tau_{rec}=1/k_{rec}$.
Test: `test_vot_ode_solution_matches_numerical_integration` (within 0.2 points of direct integration).

Fit (`seprx/signal/vot.py`): $\theta=(\log m,\log q_0,\log h,\log\tau_h,S_a)$, bounded trust region. The Gauss-Newton
covariance is inflated for correlated residuals (effective sample size):

$$
\widehat{\operatorname{Cov}}(\theta)=\hat\sigma^2\,(J^\top J)^{-1}\,\frac{1+\rho}{1-\rho},\qquad
\operatorname{SE}(\log k_{rec})=\sqrt{g^\top \widehat{\operatorname{Cov}}\,g},\ g=(0,1,\tfrac{h}{1+h},0,0).
$$

Incomplete occlusion QC: the ratio of the desaturation slopes in the second and first half of the occlusion. With
$q=0$ it equals 1, with residual inflow it is about $e^{-\epsilon q_0 T/2}<1$. Threshold 0.9.

## 3. Passive indicators and how noise confuses them (`seprx/ews/passive.py`)

OU process $dx=\lambda x\,dt+\sqrt{2D}\,dW$, sampling step $\Delta$, observation $y=x+\varepsilon$,
$\varepsilon\sim\mathcal N(0,s^2)$:

$$
\gamma_x(k)=\frac{D}{|\lambda|}\varphi^{k},\quad \varphi=e^{\lambda\Delta};\qquad
\gamma_y(0)=\frac{D}{|\lambda|}+s^2,\quad \gamma_y(k\ge1)=\gamma_x(k).
$$

Consequences:

- the variance $D/|\lambda|+s^2$ mixes $\lambda$, $D$ and $s^2$;
- $\mathrm{ACF}_y(1)=\varphi\cdot\frac{D/|\lambda|}{D/|\lambda|+s^2}$. Without measurement noise it equals $\varphi$ and
  does not depend on D;
- $\gamma_y(2)/\gamma_y(1)=\varphi$ exactly for any $D,s^2$ (unbiased but noisy, `ar1_noise_robust`);
- no passive estimator removes coloured or state-dependent noise, or non-stationarity of $\lambda$ within the window.

The exact MLE of $(\lambda,D,s^2)$ uses a scalar Kalman filter (`ou_mle`).
Tests: `test_gamma_ratio_is_robust_to_observation_noise`, `test_ou_mle`.

## 4. Fisher information: passive vs active (`seprx/ews/fisher.py`)

Passive (Whittle approximation, $n$ stationary samples):

$$
S(\omega)=\frac{q}{1-2\varphi\cos\omega+\varphi^2}+s^2,\quad q=\frac{D}{|\lambda|}(1-\varphi^2),\qquad
I_{ij}=\frac{n}{4\pi}\int_{-\pi}^{\pi}\partial_i\log S\;\partial_j\log S\;d\omega ,
$$

with nuisance parameters $(D,s^2)$ and $\operatorname{CRLB}(\lambda)=[I^{-1}]_{\lambda\lambda}$. Without measurement
noise this is the classical $\operatorname{var}\hat\varphi=(1-\varphi^2)/n$, i.e.

$$
\frac{\operatorname{sd}(\hat\lambda)}{|\lambda|}\approx\sqrt{\frac{2}{|\lambda|\,T}}\quad(|\lambda|\Delta\ll1).
$$

The relative error grows as $\lambda\to0$ for a fixed window $T$, so the passive estimate gets worse exactly where it
is needed. Test: `test_whittle_matches_ar1_closed_form` (agreement to $10^{-3}$).

Active (one probe of amplitude $A$, window $W$). The response is Gaussian:

$$
\mu_k=A e^{\lambda t_k},\qquad \Sigma=\frac{D}{|\lambda|}\varphi^{|i-j|}+s^2 I,\qquad
I_{ij}=\partial_i\mu^\top\Sigma^{-1}\partial_j\mu+\tfrac12\operatorname{tr}\!\big(\Sigma^{-1}\partial_i\Sigma\,\Sigma^{-1}\partial_j\Sigma\big)
$$

over $\theta=(A,\lambda,D,s^2)$. The first term scales with $A^2$ and is controlled by the experimenter. The second is
the passive information in the same window. Results: [06_results.md](06_results.md), section 1.

## 5. Oscillometry (`seprx/physio/oscillometry.py`, `firmware/.../oscillometry.cpp`)

The envelope of cuff pressure pulsations is an asymmetric Gaussian
$a(P)=a_{\max}\exp(-((P-\mathrm{MAP})/w_{\pm})^2)$. SBP is the point on the upper branch where $a=0.55\,a_{\max}$,
DBP the point on the lower branch where $a=0.85\,a_{\max}$. Offline: least squares fit of the envelope. Online
(firmware): a cascade of 0.5-5 Hz biquads, a peak detector with a 0.33 s refractory period, a 3-beat moving average
centred on the pressure of the middle beat, confirmation by a second beat, and interpolation of the first crossing.

## 6. Bayesian tipping forecast from the square-root law (`seprx/ews/tipping.py`)

Normalised rate $r_i=k_i/\bar k_{\text{base}}$. For a given $t_c$:

$$
r_i=a+b\sqrt{(t_c-t_i)_+}+e_i,\qquad e_i\sim\mathcal N(0,v_i),\quad v_i=(r_i\,\mathrm{SE}(\log k_i))^2+\sigma_{\text{phys}}^2,
\qquad (a,b)\sim\mathcal N(m_0,S_0).
$$

For fixed $t_c$ the model is linear in $(a,b)$, so the marginal likelihood is closed form:

$$
\log p(r\mid t_c)=\log\mathcal N\big(r;\,G m_0,\;V+G S_0G^\top\big),
$$

computed in $O(n)$ with the Woodbury identity: $P=S_0^{-1}+G^\top V^{-1}G$,
$r^\top\Sigma^{-1}r=\tilde r^\top V^{-1}\tilde r-(G^\top V^{-1}\tilde r)^\top P^{-1}(G^\top V^{-1}\tilde r)$,
$\log|\Sigma|=\log|V|+\log|S_0|+\log|P|$.
The posterior is computed on a grid of $t_c$, plus a competing "no tipping" model $r=a+b(t-t_{now})$ with a narrow
prior on the slope:

$$
p(t_c\mid r)\propto p(t_c)\,p(r\mid t_c),\qquad P(\text{tipping within }H)=\sum_{t_c\le t_{now}+H}p(t_c\mid r).
$$

Bayes factor between hypotheses: $\log BF=\log p(r\mid\sqrt{\ }\text{ family})-\log p(r\mid\text{linear decline})$,
where the first term is the likelihood averaged over the $t_c$ grid. Tests: `test_tipping_posterior_*`,
`test_bayes_factor_*`.

## 7. Alarm with a false alarm budget (`seprx/ews/cusum.py`)

Hierarchical baseline: $\beta\sim\mathcal N(m_{pop},s_{pop}^2)$, $y_i\mid\beta\sim\mathcal N(\beta,s_w^2)$.
Self-starting CUSUM on the predictive residuals

$$
z_n=\frac{y_n-m_{n-1}}{\sqrt{s_w^2+v_{n-1}}}
$$

which are iid $\mathcal N(0,1)$ in control (they are the Kalman filter innovations), so the calibration is exact.
The baseline update is winsorised ($|z|\le2.5$) and frozen after 12 tests (residual correlation after freezing is
about $v/(s_w^2+v)\approx1/13$). $S_t=\max(0,S_{t-1}+z_t-k)$, alarm when $S_t>h$.

Brook-Evans method. Discretise $[0,h]$ into $m$ states with step $w=2h/(2m-1)$, transition matrix
$R_{ij}=\Phi(c_j+\tfrac w2-c_i+k-\delta)-\Phi(c_j-\tfrac w2-c_i+k-\delta)$. Then

$$
\mathrm{ARL}=e_0^\top(I-R)^{-1}\mathbf 1,\qquad P(\mathrm{RL}\le n)=1-e_0^\top R^n\mathbf 1 .
$$

$h$ is found by bisection so that $P(\text{false alarm within 168 tests})\le 0.2$, which gives $h=4.77$,
ARL0 = 734, and ARL = 3.9 tests for a 2 sigma shift. Test: agrees with Monte Carlo to within 8%.

## 8. Adaptive probing (`seprx/ews/adaptive.py`)

The predictive distribution of a new measurement is a Gaussian mixture over hypotheses $j$ ($t_c$ grid points plus
"no tipping"): $p(y)=\sum_j w_j\mathcal N(y;\mu_j,v_j)$. Expected information gain about the event
$E_H=\{t_c\le t+H\}$:

$$
\mathrm{EIG}=H_b(P)-\mathbb E_{y}\big[H_b(P'(y))\big],\qquad
P'(y)=\frac{\sum_{j\in E_H}w_j\mathcal N(y;\mu_j,v_j)}{p(y)} ,
$$

with Monte Carlo over $y$. Policy: occlude if $P\ge p_{\text{watch}}$, or $\mathrm{EIG}\ge\varepsilon$, or 4 h or more
have passed.

## 9. DMD and Koopman (`seprx/koopman/dmd.py`)

Exact DMD: $X=U\Sigma V^*$, $\tilde A=U_r^*X'V_r\Sigma_r^{-1}$, $\tilde AW=W\Lambda$, $\Phi=X'V_r\Sigma_r^{-1}W$,
$\omega=\log\Lambda/\Delta t$. Hankel DMD is Prony's method for sums of exponentials (VOT recovery). DMD with control:
$X'=AX+BU$ via an SVD of the stacked matrix $[X;U]$. Rank from the Gavish-Donoho optimal hard threshold
$\tau=\omega(\beta)\,\mathrm{median}(\sigma_i)$, $\omega(\beta)\approx0.56\beta^3-0.95\beta^2+1.82\beta+1.43$.

Consistency check. DMD on noisy data is biased, so comparing it directly with the model does not work (the first
version gave 94% false flags). The right way is a parametric bootstrap: run the same DMD on 40 replicates of
"model plus AR(1) residual noise" and compute $z=(\omega_{\text{obs}}-\bar\omega_{\text{rep}})/\mathrm{sd}(\omega_{\text{rep}})$.
After the fix: 1-3% false flags, median $|z|\approx0.6$ (0.67 is expected for $\mathcal N(0,1)$).

## 10. Conformal prediction (`seprx/conformal/`)

The split conformal quantile $\hat q=\mathrm{Quantile}\big(\{s_i\},\lceil(n+1)(1-\alpha)\rceil/n\big)$ guarantees
$P(Y\in C(X))\ge1-\alpha$ under exchangeability. Scores: LAC $1-p_y$; APS $\sum_{c:p_c>p_y}p_c+U p_y$. Mondrian by
class means a separate quantile per endotype, so coverage holds within each endotype. This matters because confusing
MALS with immunoparalysis leads to drugs with opposite effects. Safety rule: if the set contains both MALS and
immunoparalysis, the output is "DISCORDANT, do not use for drug choice". CQR for time-to-tipping intervals:
$E_i=\max(\hat q_{lo}-y_i,\,y_i-\hat q_{hi})$.

## 11. NIRS optics (`seprx/physio/nirs.py`)

Forward model: diffuse reflectance from a semi-infinite medium (Farrell et al. 1992). Inverse model: SRS,

$$
\frac{\partial A}{\partial\rho}\approx\frac1{\ln10}\Big(\sqrt{3\mu_a\mu_s'}+\frac2\rho\Big)\ \Rightarrow\
k\mu_a(\lambda)=\frac{\big(\ln10\,\partial A/\partial\rho-2/\rho\big)^2}{3(1-h\lambda)},
$$

then a 2x2 system with the extinction coefficients (Prahl) gives $\mathrm{StO_2}=c_{HbO_2}/(c_{HbO_2}+c_{HHb})$,
independent of the scattering scale $k$. For changes, the modified Beer-Lambert law with a DPF.

## 12. Latent neural SDE (`seprx/ml/latent_sde.py`)

Prior: $dz=f_\theta(z,u_t,w)\,dt+g_\theta\,dW_t$, $y_t\sim\mathcal N(Cz_t+d,\sigma^2)$, where $w$ is a static latent
vector for the cycle. Posterior: same diffusion, drift $h_\phi(z,u,w,c_t)$. By Girsanov

$$
\mathrm{ELBO}=\mathbb E_q\Big[\sum_t\log p(y_t\mid z_t)\Big]-\mathbb E_q\!\int_0^T\tfrac12\Big\|\frac{h_\phi-f_\theta}{g_\theta}\Big\|^2dt
-\mathrm{KL}(q(z_0)\|p)-\mathrm{KL}(q(w)\|p).
$$

Readout: $\lambda_1(\hat x_t)=\max\operatorname{Re}\operatorname{eig}\,\partial f_\theta/\partial z$ along the posterior
trajectory in the window $[t_r+2,\,t_r+30]$ s, median. Online state estimation uses a bootstrap particle filter with
systematic resampling triggered by ESS (`seprx/filtering/particle.py`; the test compares it with a Kalman filter).

Free bits (v0.3). The KL term on $w$ is replaced by $\max(\mathrm{KL}(q(w)\|p),\,\lambda_{fb})$ summed per dimension,
so the optimiser has no incentive to push $q(w)$ all the way to the prior. This is the standard fix for posterior
collapse (Kingma et al., 2016).

## 13. v0.2: accuracy and efficiency

### 13.1. MAP fit for VOT instead of plain least squares (`seprx/signal/vot.py`)

The parameters $(S_a, q_0, h)$ lie on a ridge of the likelihood. With noise, the least squares optimum wanders along
the ridge and biases $k_{rec}$ by 10-30%, and the linearised SE does not see it. Multi-start with the lowest sum of
squares makes it worse (RMSE 6.5% vs 4.8%), because a lower minimum just means fitting the noise. The fix is weak
population priors on the poorly determined directions only:

$$
\hat\theta=\arg\min_\theta\;\sum_i\big(S(t_i;\theta)-y_i\big)^2+s_{\text{eff}}^2\Big[\tfrac{(S_a-0.95)^2}{0.03^2}+\tfrac{(\log\tau_h-\log 30)^2}{0.7^2}\Big],
\qquad s_{\text{eff}}^2=\hat\sigma^2\frac{1+\hat\rho}{1-\hat\rho}.
$$

$s_{\text{eff}}$ is estimated before the fit from the flat part of the baseline (variance and lag-1 autocorrelation),
so the problem is solved in one pass. The covariance is the Laplace one, $C=s_{\text{eff}}^2(J_{\text{aug}}^\top J_{\text{aug}})^{-1}$,
where the prior rows are part of the augmented Jacobian. The recovery rate $q_0(1+h)$ stays free.

### 13.2. Empirical Bayes (`seprx/ews/empirical_bayes.py`)

- Fold-to-event delay $\delta$: profile weighted least squares over training series with known shock times $e_i$,
  $t_{c,i}=e_i-\delta$, $\hat\delta=\arg\min_\delta\sum_i\sum_j w_{ij}\,\hat r_{ij}^2(\delta)$.
- Prior on $(a,b)$: method of moments corrected for estimation noise,
  $\widehat{\operatorname{var}}(a)=\operatorname{var}(\hat a_i)-\overline{\operatorname{se}^2(\hat a_i)}$.
- $\sigma_{\text{phys}}$: fixed point of $\sigma^2=\overline{\hat r^2}-\overline{(y\,\mathrm{SE})^2}$, refitting the
  weights each time.
- $p_{\text{no tip}}$ and the temper $\kappa$: chosen by cross-validated log score of $P(\text{event within }H)$
  (in-sample tuning over-fitted).
- CUSUM: $s_w^2$ is the pooled within-patient variance of $\log\tau$ during the learning phase,
  $s_{pop}^2=\operatorname{var}(\bar y_i)-s_w^2/n$.

### 13.3. Class-conditional LAC sets

The score $s(x,y)=1-\hat p_y(x)$ with a separate quantile per class gives the smallest sets with coverage
$\ge1-\alpha$ in every class (Sadinle, Lei and Wasserman, JASA 2019). Randomised APS adapts better but gives larger
sets.

### 13.4. Speed without losing accuracy

| Part | Before | After | How |
|---|---|---|---|
| Brook-Evans (calibrating $h$) | 2 s, 22,500 scalar `norm.cdf` calls | 0.09 s (0 s cached) | one vectorised `ndtr` per $m\times m$ matrix, `lru_cache`, `matrix_power` |
| Posterior over $t_c$ | ~60 ms, loop over ~300 grid points | 0.3 ms | batched 2x2 algebra (`batch_marginal`), agrees to $10^{-12}$ |
| VOT model | interpolation from a 4800-point grid | integral directly on the samples | error $<10^{-7}$ against a $10^5$-point reference |
| Consistency bootstrap | Python AR(1) loop and 200 separate SVDs | `lfilter` plus batched SVD/eig/pinv | same estimator (agrees to $10^{-9}$) |
| TNF kinetics | Euler, 2400 steps | exact solution as a sum of exponentials | error $<10^{-11}$ against `solve_ivp` (Euler was off by ~1%) |
| Sliding windows (passive indicators, MIMIC) | Python loops | `sliding_window_view`, gaps handled with lags preserved | agrees with the scalar estimators |

## 14. v0.3: calibration and honest uncertainty

### 14.1. Temperature scaling before conformal sets (`seprx/conformal/calibration.py`)

The deep endotype model is overconfident. A single temperature is fitted on the calibration split,

$$
\hat T=\arg\min_{T}\;-\frac1n\sum_i\log\operatorname{softmax}\!\big(\log\hat p(x_i)/T\big)_{y_i},\qquad \log T\in[-3,3],
$$

and then class-conditional LAC is fitted on the rescaled probabilities. Temperature scaling does not change the
argmax, so accuracy is unchanged, but the LAC scores become meaningful and the sets shrink. The calibration split is
used twice (for $T$ and for the quantile). With one scalar parameter the effect on coverage is negligible, and the
measured coverage confirms it. ECE is the usual 10-bin version.

### 14.2. Parametric bootstrap SE for the VOT fit (`fit_vot(..., se="bootstrap")`)

The Laplace SE assumes the posterior is Gaussian in $\theta$. Near the ridge it is not, and the intervals are too
narrow (experiment 13: 59% coverage for a nominal 68%, 80% for a nominal 95%). The bootstrap version simulates $B$ residual series from the fitted AR(1) noise
($\hat\sigma$, $\hat\rho$), adds them to the fitted curve, refits, and reports

$$
\operatorname{SE}_{\text{boot}}(\log k)=\max\big(\operatorname{SE}_{\text{Laplace}},\ \operatorname{sd}_b(\log \hat k_b)\big).
$$

Taking the max keeps the Laplace value as a floor when $B$ is small. With $B=30$ it costs about 2 s per fit, which is
fine at one fit per hour. It raises the coverage to 61% and 85%: better, but still short. The rest of the gap is bias
from the priors and the ridge, which a bootstrap around the fitted curve cannot see.

### 14.3. Out-of-fold decision threshold (`experiments/exp12_physionet2019.py`)

The PhysioNet utility depends on a probability threshold. Choosing it on the training predictions of the same model
is biased because the model has seen those rows (train utility 0.72 against 0.38 on test). The threshold is now chosen
on out-of-fold predictions from a GroupKFold by patient, so the training estimate of utility matches what we get on
the held-out patients.

## 15. v0.4

### 15.1. Personal prior from a joint fit (`seprx/signal/vot.py`, `patient_prior`)

For a patient's first $N$ valid tests $j=1..N$ the shape parameters $\phi=(S_a,\log\tau_h)$ are shared and
$\psi_j=(\log m_j,\log q_{0,j},\log h_j)$ are free:

$$
(\hat\phi,\hat\psi)=\arg\min\;\sum_{j=1}^{N}\frac{\|S(t;\phi,\psi_j)-y_j\|^2}{s_{\text{eff},j}^2}
+\sum_{k}\frac{(\phi_k-\mu_k)^2}{\sigma_k^2},
$$

with the population prior $(\mu,\sigma)$ from section 13.1 and $s_{\text{eff},j}$ from each test's own baseline. The
Jacobian is block-sparse (each test touches $\phi$ and its own $\psi_j$), which `least_squares` exploits through
`jac_sparsity`. The personal prior is $\mathcal N(\hat\phi_k,\ \max(1.5\,\mathrm{SE}_k,\ \text{floor}_k)^2)$, with floors
0.003 for $S_a$ and 0.07 for $\log\tau_h$, and it replaces the population prior for later tests. With $N=10$ the shared
shape is fixed by the data, so single-test fits no longer slide along the $(S_a,q_0,h)$ ridge.

In the monitor (`personal_prior_after=N`) the first $N$ tests are refitted with the personal prior and replayed, so
the CUSUM baseline and the forecast are built on one consistent series.

### 15.2. Early stopping on whole patients (`experiments/exp16_physionet_transfer.py`)

Hourly rows of one stay are strongly dependent. A random row-level validation split puts hours of the same patient in
both sets, so validation loss behaves like training loss and never triggers early stopping. The validation set is now
10% of the training patients, passed to `HistGradientBoostingClassifier.fit(X_val=..., y_val=...)`. The same rule
(split by patient, never by row) is used for every threshold and every out-of-fold estimate.

### 15.3. Reading the recovery rate out of the latent SDE (`LatentSDE.simulated_rate`)

The original readout, the largest real part of $\mathrm{eig}\,\partial f_\theta/\partial z$ along the posterior path,
is not identifiable: a 2-D latent model can put the recovery in either mode, and which one is "slowest" changes with
the seed. Over 8 seeds its Spearman correlation with $k_{rec}$ ranged from $-0.83$ to $+0.80$.

The readout that works runs the learned prior forward from the posterior state $z(t_r+2\,\mathrm{s})$ with $u=0$,
decodes $y_k=C z_k+d$, lets it settle to $y_\infty$, and fits

$$
\log|y_k-y_\infty| \approx c-\hat k\,t_k,\qquad k=0..5,
$$

so $\hat k$ is the rate at which the model's own predicted signal recovers. It lives in observation space, so it is
always a positive rate and does not depend on the latent coordinates. Picking seeds by validation ELBO (no labels)
then works, because a better fit now means a better readout.

A third variant, the eigenvalue of the mode that moves the decoder output most ($|C v_i|\,|a_i|$ with
$a=V^{-1}(z-z_{\text{ref}})$, `observed_eigenvalues`), was also tried. It had a consistent but negative correlation, so
it picks the hyperaemia mode rather than the recovery, and it is not used.

## 16. v0.6

### 16.1. Tipping model with an onset plateau and a saturating square-root law (`seprx/ews/tipping.py`)

With the v0.5 priors the median forecast time to shock was 11-13 h too late whenever the shock was 6-18 h away, and
right only in the last 6 h. Two things in the model were wrong.

1. The square-root law is asymptotic. For the two-variable system of section 1 the leading eigenvalue is
   $\lambda_1 \approx -\det J/|\mathrm{tr}\,J|$ only close to the fold; far from it the slow vascular follower $y$
   limits the rate, so $|\lambda_1|$ falls more slowly than $\sqrt{t_c-t}$. A pure square-root fit explains the
   slow early decline by putting $t_c$ later than it is.
2. Before the drift starts the patient is on a plateau, which no member of $a+b\sqrt{t_c-t}$ can follow.

The regressor is now

$$
g(\tau)=\sqrt{\frac{x\,S}{x+S}},\qquad x=\min(\tau,D)_+,\qquad \tau=t_c-t,
$$

so that $g\to\sqrt{x}$ for $x\ll S$ (the fold regime) and $g\to\sqrt S$ for $x\gg S$ (rate-limited regime), and $g$ is
flat for $t<t_c-D$ (the plateau, $D$ = time from drift onset to the fold). In other words $1/g^2=1/x+1/S$: the
squared rate is limited by whichever of the two processes is slower. $S=0$ and $D=\infty$ give the original model,
so the square-root hypothesis is nested in the new one and the Bayes factor of section 6 is unchanged.

For fixed $(t_c,D,S)$ the model $r=a+b\,g$ is still linear in $(a,b)$, so the marginal likelihood of section 6 holds
for every point of a grid: event time on a 15 min grid times $D\in\{8,12,18,27,40,60,90,\infty\}$ h times
$S\in\{0,5,10,20,40,80\}$ h, plus the straight decline of section 16.1a. The posterior over the event time sums over
the 56 shapes with prior weights $w_{D,S}$:

$$
p(t_c\mid r)\ \propto\ \sum_{D,S} w_{D,S}\; p(r\mid t_c,D,S),
$$

all in one vectorised call. Empirical Bayes (section 13.2) gets one more step: at the pooled fold-to-shock delay,
every septic training series picks the $(D,S)$ with the smallest weighted residual, and $w_{D,S}$ is the share of
picks plus a pseudo-count of 0.5 per cell. The fitted weights sit at $D$ = 12-40 h and $S$ = 10-40 h; the pure law
($S=0$) keeps 8%, "no plateau" only the pseudo-count, and the straight decline of section 16.1a a fixed 20%. The between-test variability $\sigma_{\text{phys}}$
re-estimated under the new shape drops from 0.078 to 0.053: about a third of what looked like physiological noise was
misfit of the old shape.

### 16.1a. Two guards against a wrong model

Fitted to patients from one simulator, the shape model was overconfident when the data came from somewhere else
(exp. 22): with twice the test-to-test noise its log-loss rose from 0.155 to 0.201, and under H_level (no square root at
all) from 0.17 to 0.58. Two additions fix most of that:

1. A straight decline as one more shape, $g=x/\sqrt{D}$ with $x=\min(	au,D)_+$, scaled to the same plateau $\sqrt D$
   so that one prior on $b$ fits every shape. The training cohort comes from H_dyn and never picks it, so it is given a
   fixed 20% of the prior mass: that is the share the forecaster keeps for the alternative hypothesis, a judgment
   call shown with its trade-off in docs/06, section 26.
2. A per-patient noise level. With second differences $d_i=r_{i+1}-2r_i+r_{i-1}$, which remove a local linear trend,
   and the median, so that the steep hours just before a fold do not count as noise,

   $$\hat s^2=rac{\mathrm{median}(d_i^2)}{0.4549\cdot 6}-\overline{v_{	ext{meas}}},\qquad
   \sigma^2_{	ext{patient}}=rac{n_0\,\sigma_{	ext{phys}}^2+m\,\hat s^2}{n_0+m},$$

   where $m$ is the number of second differences and $n_0=10$: the population value counts as ten tests. For white
   noise $\mathrm{Var}(d)=6s^2$ and the median of a squared standard normal is 0.4549. A patient as noisy as the
   training cohort keeps $\sigma_{	ext{phys}}$; a noisier one gets a wider likelihood and less confident forecasts.

### 16.2. Scoring the monitor in real time (`experiments/exp21_realtime_pipeline.py`)

A refit with the personal prior changes earlier fits. The device can show the refitted numbers only from the moment
of the refit on, so in exp. 21 every forecast is the one the monitor returned when that test came in, and an alarm
counts from the time it was shown. The monitor itself now works that way: a replay never moves an alarm into the past.
An alarm that was already shown stays shown; one that appears only on re-analysis is raised at the time of the refit.

### 16.3. Personal prior refreshed at 3, 6 and 10 tests

`patient_prior` on $n$ tests is the posterior of the shared $(S_a,\log\tau_h)$ under the population prior, so it is
usable from $n=3$: with few tests it is wide (its SD is the joint SE times 1.5) and it narrows as tests come in. The
monitor now takes a schedule, `personal_prior_after=(3, 6, 10)`: at each step it rebuilds the prior from all tests so
far, refits and replays them; after the last step the prior is frozen, so a slow drift of the patient is not absorbed
into it.

### 16.4. A repeat test before an alarm

The test-to-test variability of $\log\tau_{rec}$ is about 6.5%, and the default CUSUM is calibrated for a 20% chance of
one false alarm in a 7-day stay (the shipped v0.6 settings use 5%). Many false alarms are one test that happens to be
high, which is something an active probe can check: when the alarm condition is first met, the monitor asks for a
repeat test 15 min later and decides on it.
The CUSUM is rolled back to the state before the triggering test and updated with the mean of the two values of
$\log\tau$; the forecaster gets both tests as separate observations. Under the null the mean has variance
$(s_w^2/2+v)/(s_w^2+v)<1$ in the CUSUM's units, so the run-length calibration of section 7 becomes conservative,
while a real shift $\delta$ keeps its full size in the mean. If the repeat test fails quality control the next valid
test decides, and if none arrives within an hour the alarm is raised anyway. The cost is one extra occlusion per
candidate alarm and 15 min of lead time. Results, and why it is off by default: docs/06, section 24.
