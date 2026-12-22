# 04. Mathematics

All formulas of the project in one place. The name in brackets after a heading is the module that computes it, and most
sections end with the test that checks it. Sections 13 to 16 describe later improvements of earlier sections; section 17
covers the statistics used on real data.

## 1. A system with a tipping point (`seprx/physio/systemic.py`)

The simulated patient has two variables: a reserve $x$ and a slow "vascular tone" $y$ that follows it.

$$
dx = s\,[\,x - x^3 + \mu(t) + c\,(y-x)\,]\,dt + \sigma_x\,dW_1,\qquad
dy = s\,\gamma\,(x-y)\,dt + \sigma_y\,dW_2 .
$$

In equilibrium $y=x$, so the resting states solve $x-x^3+\mu=0$ whatever $c$ and $\gamma$ are. The Jacobian there is

$$
J/s=\begin{pmatrix}1-3x^2-c & c\\ \gamma & -\gamma\end{pmatrix},\qquad \det(J/s)=\gamma\,(3x^2-1).
$$

The upper resting state disappears where the determinant is zero, at $x_f=1/\sqrt3$ and
$\mu_c=-2/(3\sqrt3)\approx-0.385$. That is the fold, the same as in one dimension.

How does recovery slow down on the way there? Expand $f(x)=x-x^3+\mu$ around the fold: $f'(x_f)=0$ and
$f''(x_f)=-2\sqrt3$. A resting state $x^*=x_f+\delta$ then satisfies $(\mu-\mu_c)+\tfrac12 f''\delta^2=0$, which gives
$\delta=\sqrt{(\mu-\mu_c)/\sqrt3}$. One of the two eigenvalues is small, and for it
$\lambda_1\approx\det J/\operatorname{tr}J$:

$$
\lambda_1 \approx -\,C\sqrt{\mu-\mu_c}\quad\Longrightarrow\quad \lambda_1^2 \propto (t_c-t)\ \text{ for } \mu(t)=\mu_0-rt .
$$

This is the square-root law (Wissel 1984) on which the whole project rests. If the stress $\mu$ grows steadily, the
square of the recovery rate falls along a straight line and hits zero at the moment of collapse.

Test: `tests/test_physio.py::test_fold_location_and_sqrt_law`, the ratio $\lambda_1^2/(\mu-\mu_c)$ stays constant within
5%.

## 2. Oxygen in the muscle during a cuff test (`seprx/physio/microvascular.py`)

Blood brings oxygen, tissue uses it:

$$
\frac{dS}{dt}=q(t)\,(S_a-S)-m .
$$

$S$ is the oxygen saturation of the tissue, $S_a$ that of arterial blood, $q$ the flow and $m$ the consumption.

| Phase | $q(t)$ | Solution |
|---|---|---|
| rest | $q_0$ | $S_b=S_a-m/q_0$ |
| occlusion | $0$ | $S=S_b-m(t-t_{occ})$, linear desaturation with slope $-m$ |
| incomplete occlusion | $\epsilon q_0$ | exponential approach to $S_a-m/(\epsilon q_0)$, so the desaturation slows down |
| release | $q_0(1+h\,e^{-(t-t_r)/\tau_h})$ | see below (reactive hyperaemia) |

After release the equation is still linear, only its coefficient changes with time. With
$Q(t)=\int_0^t q = q_0\big[t+h\tau_h(1-e^{-t/\tau_h})\big]$ and $u=S-S_a$ it becomes $\dot u=-q u - m$, and

$$
S(t)=S_a-(S_a-S_0)\,e^{-Q(t)}-m\,e^{-Q(t)}\!\int_0^t e^{Q(s)}ds .
$$

The factor $e^{Q}$ grows quickly, so the code pulls the largest one out of the integral:
$\int e^{Q(s)}ds = e^{Q_{\max}}\int e^{Q(s)-Q_{\max}}ds$. The number we are after is $k_{rec}=q_0(1+h)$, the speed at
the first moment after release, and $\tau_{rec}=1/k_{rec}$. Test: `test_vot_ode_solution_matches_numerical_integration`,
within 0.2 points of a direct integration.

**The fit** (`seprx/signal/vot.py`) has five parameters, $\theta=(\log m,\log q_0,\log h,\log\tau_h,S_a)$. Neighbouring
samples are correlated, which makes naive errors too small, so the covariance is inflated by the lag-1 correlation
$\rho$ of the residuals:

$$
\widehat{\operatorname{Cov}}(\theta)=\hat\sigma^2\,(J^\top J)^{-1}\,\frac{1+\rho}{1-\rho},\qquad
\operatorname{SE}(\log k_{rec})=\sqrt{g^\top \widehat{\operatorname{Cov}}\,g},\ g=(0,1,\tfrac{h}{1+h},0,0).
$$

**Was the cuff really closed?** With no flow, oxygen falls along a straight line. With a small leak it bends. The ratio
of the slopes in the second and first half of the occlusion is 1 in the first case and about $e^{-\epsilon q_0 T/2}<1$
in the second. Tests below 0.9 are rejected.

## 3. What passive indicators really measure (`seprx/ews/passive.py`)

Take an Ornstein-Uhlenbeck process $dx=\lambda x\,dt+\sqrt{2D}\,dW$, sampled every $\Delta$, and observe
$y=x+\varepsilon$ with $\varepsilon\sim\mathcal N(0,s^2)$:

$$
\gamma_x(k)=\frac{D}{|\lambda|}\varphi^{k},\quad \varphi=e^{\lambda\Delta};\qquad
\gamma_y(0)=\frac{D}{|\lambda|}+s^2,\quad \gamma_y(k\ge1)=\gamma_x(k).
$$

- The variance $D/|\lambda|+s^2$ mixes three things: recovery, strength of the noise and measurement error.
- The lag-1 autocorrelation is $\varphi\cdot\frac{D/|\lambda|}{D/|\lambda|+s^2}$. Without measurement error it is just
  $\varphi$, and $D$ drops out.
- The ratio $\gamma_y(2)/\gamma_y(1)=\varphi$ holds for any $D$ and $s^2$. It is unbiased and noisy
  (`ar1_noise_robust`).
- Coloured noise, noise that depends on the state, or a rate that drifts during the window defeat all of them.

The exact maximum likelihood estimate of $(\lambda,D,s^2)$ uses a scalar Kalman filter (`ou_mle`). Tests:
`test_gamma_ratio_is_robust_to_observation_noise`, `test_ou_mle`.

## 4. How much can be learned: watching and probing (`seprx/ews/fisher.py`)

**Watching.** For $n$ samples of a stationary process the Whittle approximation gives the information matrix

$$
S(\omega)=\frac{q}{1-2\varphi\cos\omega+\varphi^2}+s^2,\quad q=\frac{D}{|\lambda|}(1-\varphi^2),\qquad
I_{ij}=\frac{n}{4\pi}\int_{-\pi}^{\pi}\partial_i\log S\;\partial_j\log S\;d\omega ,
$$

$D$ and $s^2$ are unknown as well, so the bound for the rate is
$\operatorname{CRLB}(\lambda)=[I^{-1}]_{\lambda\lambda}$. Without measurement error it reduces to the classical
$\operatorname{var}\hat\varphi=(1-\varphi^2)/n$, or

$$
\frac{\operatorname{sd}(\hat\lambda)}{|\lambda|}\approx\sqrt{\frac{2}{|\lambda|\,T}}\quad(|\lambda|\Delta\ll1).
$$

For a window of fixed length the relative error grows as $\lambda\to0$. Watching gets worse exactly where it matters.
Test: `test_whittle_matches_ar1_closed_form`, agreement to $10^{-3}$.

**Probing.** One push of size $A$, observed for a time $W$:

$$
\mu_k=A e^{\lambda t_k},\qquad \Sigma=\frac{D}{|\lambda|}\varphi^{|i-j|}+s^2 I,\qquad
I_{ij}=\partial_i\mu^\top\Sigma^{-1}\partial_j\mu+\tfrac12\operatorname{tr}\!\big(\Sigma^{-1}\partial_i\Sigma\,\Sigma^{-1}\partial_j\Sigma\big)
$$

over $\theta=(A,\lambda,D,s^2)$. The first term grows with $A^2$, and $A$ is chosen by whoever does the experiment. The
second term is what the same window would give without a push. Numbers are in [06_results.md](06_results.md), section 1.

## 5. Blood pressure from the cuff (`seprx/physio/oscillometry.py`, `firmware/bench_esp32/src/oscillometry.cpp`)

While the cuff inflates, the pulse shakes it, most strongly near the mean pressure. The strength follows a lopsided bell
curve $a(P)=a_{\max}\exp(-((P-\mathrm{MAP})/w_{\pm})^2)$. The systolic pressure is where the upper branch has fallen to
$0.55\,a_{\max}$, the diastolic where the lower one has fallen to $0.85\,a_{\max}$.

The Python version fits the curve afterwards. The firmware has to decide while the pump runs: a cascade of filters for
0.5-5 Hz, peaks at least 0.33 s apart, an average over three beats assigned to the pressure of the middle one, a second
beat as confirmation, and interpolation of the first crossing.

## 6. Forecast of the time to shock (`seprx/ews/tipping.py`)

Divide every rate by the patient's baseline, $r_i=k_i/\bar k_{\text{base}}$. For a given tipping time $t_c$ the law of
section 1 reads

$$
r_i=a+b\sqrt{(t_c-t_i)_+}+e_i,\qquad e_i\sim\mathcal N(0,v_i),\quad v_i=(r_i\,\mathrm{SE}(\log k_i))^2+\sigma_{\text{phys}}^2,
\qquad (a,b)\sim\mathcal N(m_0,S_0).
$$

This is linear in $(a,b)$, so both can be integrated out exactly:

$$
\log p(r\mid t_c)=\log\mathcal N\big(r;\,G m_0,\;V+G S_0G^\top\big),
$$

The Woodbury identity makes that $O(n)$. With $P=S_0^{-1}+G^\top V^{-1}G$:
$r^\top\Sigma^{-1}r=\tilde r^\top V^{-1}\tilde r-(G^\top V^{-1}\tilde r)^\top P^{-1}(G^\top V^{-1}\tilde r)$ and
$\log|\Sigma|=\log|V|+\log|S_0|+\log|P|$.

The program evaluates it for a grid of tipping times and for a rival, "no tipping", with $r=a+b(t-t_{now})$ and a slope
that is probably small:

$$
p(t_c\mid r)\propto p(t_c)\,p(r\mid t_c),\qquad P(\text{tipping within }H)=\sum_{t_c\le t_{now}+H}p(t_c\mid r).
$$

**Is it a tipping point at all?** The Bayes factor compares the square root with a straight decline:
$\log BF=\log p(r\mid\sqrt{\ }\text{ family})-\log p(r\mid\text{linear decline})$, the first term averaged over the grid
of $t_c$. Tests: `test_tipping_posterior_*`, `test_bayes_factor_*`.

## 7. An alarm with a budget for false alarms (`seprx/ews/cusum.py`)

Each patient has a baseline $\beta\sim\mathcal N(m_{pop},s_{pop}^2)$ that the device learns from the first tests,
$y_i\mid\beta\sim\mathcal N(\beta,s_w^2)$. Every new value is compared with what the earlier ones predict:

$$
z_n=\frac{y_n-m_{n-1}}{\sqrt{s_w^2+v_{n-1}}}
$$

As long as nothing changes, these $z_n$ are independent standard normal numbers (they are the innovations of a Kalman
filter), and the calibration below is exact. Outliers are clipped at 2.5, and after 12 tests the baseline is frozen. The
remaining correlation is about $v/(s_w^2+v)\approx1/13$. The alarm adds up what exceeds $k$,
$S_t=\max(0,S_{t-1}+z_t-k)$, and fires at $S_t>h$.

In code one step is short:

```python
        sd = np.sqrt(self.prior.s_w**2 + self.v)
        z = (log_tau - self.m) / sd
```

To choose $h$, cut $[0,h]$ into $m$ states of width $w=2h/(2m-1)$. The sum then moves between them as a Markov chain
with $R_{ij}=\Phi(c_j+\tfrac w2-c_i+k-\delta)-\Phi(c_j-\tfrac w2-c_i+k-\delta)$ (Brook and Evans), and

$$
\mathrm{ARL}=e_0^\top(I-R)^{-1}\mathbf 1,\qquad P(\mathrm{RL}\le n)=1-e_0^\top R^n\mathbf 1 .
$$

Bisection finds the $h$ with a 20% chance of a false alarm in 168 hourly tests: $h=4.77$. On average it takes 734 tests
to a false alarm and 3.9 tests to notice a shift of two standard deviations. A Monte Carlo test agrees within 8%.

## 8. Is the next cuff closure worth it? (`seprx/ews/adaptive.py`)

Before measuring, the forecast already says what the next value might be: a mixture over all tipping times and "no
tipping", $p(y)=\sum_j w_j\mathcal N(y;\mu_j,v_j)$. The value of a test is how much it is expected to reduce the
uncertainty about the event $E_H=\{t_c\le t+H\}$:

$$
\mathrm{EIG}=H_b(P)-\mathbb E_{y}\big[H_b(P'(y))\big],\qquad
P'(y)=\frac{\sum_{j\in E_H}w_j\mathcal N(y;\mu_j,v_j)}{p(y)} ,
$$

computed by drawing $y$. The cuff closes if the probability of shock is above a threshold, if the expected gain is large
enough, or if four hours have passed.

## 9. Does the curve fit the model? DMD (`seprx/koopman/dmd.py`)

Dynamic mode decomposition reads decay rates directly from data without knowing the model: $X=U\Sigma V^*$,
$\tilde A=U_r^*X'V_r\Sigma_r^{-1}$, $\tilde AW=W\Lambda$, $\Phi=X'V_r\Sigma_r^{-1}W$, $\omega=\log\Lambda/\Delta t$. On
a Hankel matrix this is Prony's method for sums of exponentials. With an input, $X'=AX+BU$ is solved through an SVD of
the stacked matrix $[X;U]$. The rank follows from the threshold of Gavish and Donoho,
$\tau=\omega(\beta)\,\mathrm{median}(\sigma_i)$ with $\omega(\beta)\approx0.56\beta^3-0.95\beta^2+1.82\beta+1.43$.

On noisy data DMD is biased, so its rate must not be compared with the model directly. My first version did that and
flagged 94% of perfectly good tests. The way out is to treat model and data alike: simulate 40 copies of the fitted
curve with noise of the same kind, run DMD on each, and ask where the real one lies,
$z=(\omega_{\text{obs}}-\bar\omega_{\text{rep}})/\mathrm{sd}(\omega_{\text{rep}})$. Now 1-3% are flagged and the median
of $|z|$ is about 0.6, close to the 0.67 of a standard normal.

## 10. Sets that contain the truth (`seprx/conformal/`)

Take a calibration sample that the classifier has not seen, compute how badly it did on each true label ($s_i$), and use
the quantile $\hat q=\mathrm{Quantile}\big(\{s_i\},\lceil(n+1)(1-\alpha)\rceil/n\big)$ as threshold for new patients. If
they come from the same population, $P(Y\in C(X))\ge1-\alpha$, whatever the classifier is.

Two scores are implemented, LAC $1-p_y$ and APS $\sum_{c:p_c>p_y}p_c+U p_y$. The quantile is taken separately for each
endotype, since an average guarantee could hide that one endotype is usually missed, and the drugs for the two extremes
work in opposite directions. If both extremes are in the set, the answer is "DISCORDANT, do not use for drug choice".
For the time to shock the same idea is applied to intervals (CQR) with $E_i=\max(\hat q_{lo}-y_i,\,y_i-\hat q_{hi})$.

## 11. Oxygen from light (`seprx/physio/nirs.py`)

The simulator computes the reflected light by diffusion theory (Farrell et al. 1992). The inverse, spatially resolved
spectroscopy, needs only how fast the light fades with distance:

$$
\frac{\partial A}{\partial\rho}\approx\frac1{\ln10}\Big(\sqrt{3\mu_a\mu_s'}+\frac2\rho\Big)\ \Rightarrow\
k\mu_a(\lambda)=\frac{\big(\ln10\,\partial A/\partial\rho-2/\rho\big)^2}{3(1-h\lambda)},
$$

At two wavelengths this gives two equations for oxygenated and deoxygenated haemoglobin (extinction coefficients by
Prahl). Their ratio is $\mathrm{StO_2}=c_{HbO_2}/(c_{HbO_2}+c_{HHb})$, and the unknown scattering factor $k$ cancels.
Changes in time use the modified Beer-Lambert law.

## 12. Neural SDE (`seprx/ml/latent_sde.py`)

A hidden state moves as $dz=f_\theta(z,u_t,w)\,dt+g_\theta\,dW_t$ and is seen through
$y_t\sim\mathcal N(Cz_t+d,\sigma^2)$. Here $u_t$ is the cuff pressure and $w$ a constant of the single test. The
approximate posterior has the same noise and another drift $h_\phi(z,u,w,c_t)$. Girsanov's theorem gives the training
objective:

$$
\mathrm{ELBO}=\mathbb E_q\Big[\sum_t\log p(y_t\mid z_t)\Big]-\mathbb E_q\!\int_0^T\tfrac12\Big\|\frac{h_\phi-f_\theta}{g_\theta}\Big\|^2dt
-\mathrm{KL}(q(z_0)\|p)-\mathrm{KL}(q(w)\|p).
$$

The rate is read as $\max\operatorname{Re}\operatorname{eig}\,\partial f_\theta/\partial z$ along the inferred path,
median over $[t_r+2,\,t_r+30]$ s. Live tracking uses a particle filter with systematic resampling
(`seprx/filtering/particle.py`), which a test compares with a Kalman filter.

Training tends to ignore $w$, because every use of it costs a KL penalty. Free bits (Kingma et al., 2016) let a small
amount of information through free of charge: the penalty is $\max(\mathrm{KL}(q(w)\|p),\,\lambda_{fb})$ per dimension.

## 13. Better fits, faster code

### 13.1. Priors in the fit of a cuff test (`seprx/signal/vot.py`)

$S_a$, $q_0$ and $h$ can trade against each other with hardly any change in the curve. The likelihood is a ridge, and
with noise the least squares solution wanders along it and shifts $k_{rec}$ by 10-30% without the standard error
noticing. More starting points make it worse (6.5% against 4.8%): a lower sum of squares then means a better fit to the
noise. What helps is a weak prior on the two directions that the data cannot settle:

$$
\hat\theta=\arg\min_\theta\;\sum_i\big(S(t_i;\theta)-y_i\big)^2+s_{\text{eff}}^2\Big[\tfrac{(S_a-0.95)^2}{0.03^2}+\tfrac{(\log\tau_h-\log 30)^2}{0.7^2}\Big],
\qquad s_{\text{eff}}^2=\hat\sigma^2\frac{1+\hat\rho}{1-\hat\rho}.
$$

$s_{\text{eff}}$ comes from the flat minute before the cuff closes, so one pass is enough. The covariance is
$C=s_{\text{eff}}^2(J_{\text{aug}}^\top J_{\text{aug}})^{-1}$, with the priors as extra rows of the Jacobian. There is
no prior on the recovery rate itself.

### 13.2. Learning the settings from training patients (`seprx/ews/empirical_bayes.py`)

- The delay $\delta$ between fold and visible shock: weighted least squares over training patients with known shock
  times $e_i$, $t_{c,i}=e_i-\delta$, $\hat\delta=\arg\min_\delta\sum_i\sum_j w_{ij}\,\hat r_{ij}^2(\delta)$.
- The prior for $(a,b)$: moments, with the estimation error taken out,
  $\widehat{\operatorname{var}}(a)=\operatorname{var}(\hat a_i)-\overline{\operatorname{se}^2(\hat a_i)}$.
- The scatter of a patient from test to test: a fixed point of
  $\sigma^2=\overline{\hat r^2}-\overline{(y\,\mathrm{SE})^2}$.
- The weight of "no tipping" and the softening $\kappa$: chosen by the cross-validated log score of
  $P(\text{event within }H)$. Choosing them on the same data overfits.
- The alarm: $s_w^2$ is the pooled variance of $\log\tau$ within patients while they are still stable, and
  $s_{pop}^2=\operatorname{var}(\bar y_i)-s_w^2/n$.

### 13.3. Smaller sets

The score $s(x,y)=1-\hat p_y(x)$ with one quantile per class gives the smallest sets that still cover every class
(Sadinle, Lei and Wasserman, JASA 2019). Randomised APS adapts better to single patients and pays with larger sets.

### 13.4. Speed

| Part | Before | After | How |
|---|---|---|---|
| Brook-Evans (calibrating $h$) | 2 s, 22,500 scalar `norm.cdf` calls | 0.09 s (0 s cached) | one vectorised `ndtr` per $m\times m$ matrix, `lru_cache`, `matrix_power` |
| Posterior over $t_c$ | ~60 ms, loop over ~300 grid points | 0.3 ms | batched 2x2 algebra (`batch_marginal`), agrees to $10^{-12}$ |
| VOT model | interpolation from a 4800-point grid | integral directly on the samples | error $<10^{-7}$ against a $10^5$-point reference |
| Consistency bootstrap | Python AR(1) loop and 200 separate SVDs | `lfilter` plus batched SVD/eig/pinv | same estimator (agrees to $10^{-9}$) |
| TNF kinetics | Euler, 2400 steps | exact solution as a sum of exponentials | error $<10^{-11}$ against `solve_ivp` (Euler was off by ~1%) |
| Sliding windows (passive indicators, MIMIC) | Python loops | `sliding_window_view`, gaps handled with lags preserved | agrees with the scalar estimators |

## 14. How sure is the model?

### 14.1. Temperature (`seprx/conformal/calibration.py`)

The network for endotypes is too sure of itself. One number, fitted on the calibration patients, softens it:

$$
\hat T=\arg\min_{T}\;-\frac1n\sum_i\log\operatorname{softmax}\!\big(\log\hat p(x_i)/T\big)_{y_i},\qquad \log T\in[-3,3],
$$

The most likely class stays the same and so does the accuracy, but the probabilities start to mean something and the
sets shrink. The calibration patients are used twice, for $T$ and for the quantile. With a single number that hardly
matters, and the measured coverage agrees. The calibration error (ECE) uses 10 bins.

### 14.2. Bootstrap error of a fit (`fit_vot(..., se="bootstrap")`)

The usual standard error assumes that the posterior is a Gaussian. On the ridge it is not: intervals of 68% covered 59%,
those of 95% covered 80% (experiment 13). The bootstrap adds simulated noise of the same strength and correlation to the
fitted curve, fits again, and reports

$$
\operatorname{SE}_{\text{boot}}(\log k)=\max\big(\operatorname{SE}_{\text{Laplace}},\ \operatorname{sd}_b(\log \hat k_b)\big).
$$

With 30 repetitions, about 2 s, coverage rises to 61% and 85%. What is still missing is bias, and a bootstrap around the
fitted curve cannot see it. Section 15.1 deals with that.

### 14.3. A threshold the model has not seen (`experiments/exp12_physionet2019.py`)

The Challenge score needs a yes or no. A threshold chosen on training predictions looks wonderful in training (0.72) and
is not (0.38 on test patients), since the model knows those rows by heart. It is now chosen on predictions from folds
that left the patient out.

## 15. Knowing the patient

### 15.1. A personal prior (`patient_prior` in `seprx/signal/vot.py`)

In the first $N$ valid tests of a patient, $\phi=(S_a,\log\tau_h)$ is the same and
$\psi_j=(\log m_j,\log q_{0,j},\log h_j)$ is free:

$$
(\hat\phi,\hat\psi)=\arg\min\;\sum_{j=1}^{N}\frac{\|S(t;\phi,\psi_j)-y_j\|^2}{s_{\text{eff},j}^2}
+\sum_{k}\frac{(\phi_k-\mu_k)^2}{\sigma_k^2},
$$

The start values $(\mu,\sigma)$ are the population prior of 13.1. The Jacobian is mostly empty, which `least_squares`
uses through `jac_sparsity`. For later tests the prior becomes
$\mathcal N(\hat\phi_k,\ \max(1.5\,\mathrm{SE}_k,\ \text{floor}_k)^2)$ with floors of 0.003 for $S_a$ and 0.07 for
$\log\tau_h$. Since the shape is now known, single fits stop sliding along the ridge.

When the prior is ready, the monitor fits the earlier tests again and replays them, so alarm and forecast rest on one
consistent series.

### 15.2. Hold out patients, not hours (`experiments/exp16_physionet_transfer.py`)

Hours of one stay resemble each other. If a random 10% of hours is held out, both sides contain the same people, and the
validation loss behaves like a training loss that never tells the model to stop. Validation is therefore done on 10% of
the patients. The same holds for every threshold and every out-of-fold number in this repository.

### 15.3. A readout that does not depend on luck (`LatentSDE.simulated_rate`)

A two-dimensional hidden state can store the recovery in either direction, and the "slowest" one changes with the random
start: over 8 seeds the correlation with $k_{rec}$ went from $-0.83$ to $+0.80$. The alternative lets the trained model
run forward from $z(t_r+2\,\mathrm{s})$ with an open cuff, decodes $y_k=C z_k+d$, waits for the end value $y_\infty$ and
fits

$$
\log|y_k-y_\infty| \approx c-\hat k\,t_k,\qquad k=0..5,
$$

so $\hat k$ is the speed at which the model's own signal recovers. That is always positive and does not care how the
hidden state is oriented. A third idea, the mode that moves the output most ($|C v_i|\,|a_i|$ with
$a=V^{-1}(z-z_{\text{ref}})$, `observed_eigenvalues`), follows the blood rush and not the recovery, and is not used.
With four times more data the plain eigenvalue works as well ([06](06_results.md), section 27).

## 16. The forecast, second version

### 16.1. A plateau and a ceiling (`seprx/ews/tipping.py`)

The first forecast was 11-13 h late for patients who were 6-18 h away from shock. Two assumptions were wrong.

1. The square root is valid close to the fold. Further away the slow variable $y$ of section 1 limits the speed, since
   $\lambda_1 \approx -\det J/|\mathrm{tr}\,J|$ no longer holds, and the rate falls less than $\sqrt{t_c-t}$ predicts.
   The fit explained this by moving $t_c$ into the future.
2. Before the decline begins there is a plateau, and no curve of the form $a+b\sqrt{t_c-t}$ has one.

The new shape has both:

$$
g(\tau)=\sqrt{\frac{x\,S}{x+S}},\qquad x=\min(\tau,D)_+,\qquad \tau=t_c-t,
$$

Near the fold ($x\ll S$) it is the square root, far away ($x\gg S$) it levels off at $\sqrt S$, and before $t_c-D$ it is
flat. Written as $1/g^2=1/x+1/S$ it says that the slower of two processes sets the pace. The old model is the special
case $S=0$, $D=\infty$, so the hypothesis and its Bayes factor do not change. In code:

```python
    x = np.clip(np.minimum(np.asarray(tau, float), onset_h), 0.0, None)
    if sat_h < 0:
        return x / np.sqrt(onset_h if np.isfinite(onset_h) else 1e4)
    if sat_h == 0:
        return np.sqrt(x)
    return np.sqrt(x * sat_h / (x + sat_h))
```

For fixed $(t_c,D,S)$ the model is linear as before, and section 6 applies to each point of a grid: $t_c$ every 15
minutes, $D\in\{8,12,18,27,40,60,90,\infty\}$ h, $S\in\{0,5,10,20,40,80\}$ h, and the straight decline of 16.1a. The 56
shapes are averaged with weights learned from training patients:

$$
p(t_c\mid r)\ \propto\ \sum_{D,S} w_{D,S}\; p(r\mid t_c,D,S),
$$

Each septic training patient votes for the shape that fits best, and every shape gets half a vote for free. The votes
went to $D$ = 12-40 h and $S$ = 10-40 h. The pure law kept 8%, "no plateau" only its half vote, and the straight decline
has a fixed 20%. The scatter blamed on physiology fell from 0.078 to 0.053, so a third of it had been misfit.

### 16.1a. Two guards against a wrong model

Patients from another simulator showed that the new forecast was too confident (experiment 22). With twice the noise its
log-loss went from 0.155 to 0.201, and for patients without any tipping point from 0.17 to 0.58. Two additions repair
most of it.

1. One more shape, a straight decline $g=x/\sqrt{D}$ with $x=\min(\tau,D)_+$, scaled so that its plateau is $\sqrt D$
   like the others. Training patients have a tipping point and never vote for it, so it holds a fixed 20% of the prior.
   How much it should hold is a matter of judgment; [06](06_results.md), section 26, shows what each choice costs.
2. A noise level for each patient. Second differences $d_i=r_{i+1}-2r_i+r_{i-1}$ remove any steady trend, and the median
   ignores the steep last hours:

   $$\hat s^2=\frac{\mathrm{median}(d_i^2)}{0.4549\cdot 6}-\overline{v_{\text{meas}}},\qquad
   \sigma^2_{\text{patient}}=\frac{n_0\,\sigma_{\text{phys}}^2+m\,\hat s^2}{n_0+m},$$

   where $m$ is the number of differences and $n_0=10$, so the population value counts like ten tests. The constants
   come from $\mathrm{Var}(d)=6s^2$ for white noise and from the median 0.4549 of a squared standard normal. A noisier
   patient gets a wider and more cautious forecast.

### 16.2. Scoring in real time (`experiments/exp21_realtime_pipeline.py`)

When the personal prior arrives, earlier fits change. A real device cannot go back and show better numbers in the past.
So each forecast is scored as it stood when the test came in, and an alarm counts from the moment it was on the screen.
The monitor follows the same rule: replaying old tests never moves an alarm into the past, an alarm once shown stays,
and one that appears only in the replay is raised now.

### 16.3. When to update the personal prior

Three tests are enough to start. The prior is wide then (its standard error times 1.5) and narrows with more tests. The
monitor updates it after 3, 6 and 10 tests, `personal_prior_after=(3, 6, 10)`, and then freezes it, so that a slow
illness is not mistaken for the patient's nature.

### 16.4. Asking twice

From test to test $\log\tau_{rec}$ varies by about 6.5%, and the default alarm accepts a 20% chance of one false alarm
in seven days (the shipped settings 5%). Many of these are one high value, and an active device can measure
again. If the alarm condition is met, the monitor asks for a second test 15 minutes later, takes the alarm sum back to
where it was and adds the mean of both values. The forecast gets both.

Without a real change the mean has the variance $(s_w^2/2+v)/(s_w^2+v)<1$ in units of the alarm, so the false alarm rate
of section 7 becomes an upper limit. A real shift keeps its size. If the second test fails, the next valid one decides,
and if none comes within an hour the alarm is raised anyway. The price is one more closure and 15 minutes. It is off by
default; [06](06_results.md), section 24, explains why.

## 17. Statistics on real data (`seprx/stats/matched.py`)

### 17.1. Matched AUROC

Each septic patient $i$ is compared only with their own controls $j=1..m_i$, people of the same hospital read at the
same hour:

$$
A_i=\frac1{m_i}\sum_{j}\Big[\mathbf 1(x_{ij}<x_i)+\tfrac12\,\mathbf 1(x_{ij}=x_i)\Big],\qquad \hat A=\frac1n\sum_i A_i .
$$

0.5 means that a case cannot be told from its controls. A long-staying patient can be a control for several cases, which
ties the sets together, so the variance is clustered twice, by case and by control (Cameron, Gelbach and Miller 2011):

```python
    e = w * (win - m)
    v_case = np.sum(np.bincount(s, weights=e) ** 2) * used / (used - 1)
    v_ctrl = np.sum(np.bincount(who, weights=e) ** 2)
    var = v_case + max(0.0, v_ctrl - np.sum(e**2))
```

### 17.2. Showing that nothing is there

A large p value does not prove absence. Before the run I therefore fixed a range, 0.45 to 0.55, inside which a signal
would be useless for a warning. If the whole 90% interval lies in it, two one-sided tests at 5% have rejected everything
outside. For the opposite question, whether any of the eight indicators works, the p values are corrected by Holm's
method.

### 17.3. Pooling published studies

Studies report slopes in different ways, so each is turned into a standardised difference with the small-sample
correction of Hedges, $g=\big(1-\tfrac{3}{4(n_1+n_2-2)-1}\big)(\bar x_1-\bar x_2)/s_p$. Quartiles are converted to mean
and standard deviation by the formulas of Wan et al. (2014). The random-effects mean uses the between-study variance of
DerSimonian and Laird. With four studies the normal interval would be too narrow, so it is the one of Hartung and Knapp
with $k-1$ degrees of freedom, and its scale factor is not allowed below 1.

Tests: `tests/test_matched.py`.
