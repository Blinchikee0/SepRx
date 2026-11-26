# 04. Математика SepRx

Каждый раздел указывает модуль, где формула реализована, и тест, который её проверяет.

---

## 1. Системная модель со складкой (`seprx/physio/systemic.py`)

Состояние $z=(x,y)$: $x$ — резерв компенсации, $y$ — медленный «сосудистый тонус»:

$$
dx = s\,[\,x - x^3 + \mu(t) + c\,(y-x)\,]\,dt + \sigma_x\,dW_1,\qquad
dy = s\,\gamma\,(x-y)\,dt + \sigma_y\,dW_2 .
$$

В равновесии $y=x$, так что равновесия — корни $x-x^3+\mu=0$ при любых $c,\gamma$. Якобиан

$$
J/s=\begin{pmatrix}1-3x^2-c & c\\ \gamma & -\gamma\end{pmatrix},\qquad \det(J/s)=\gamma\,(3x^2-1).
$$

Складка 2-D системы совпадает со складкой 1-D: $x_f=1/\sqrt3$, $\mu_c=-2/(3\sqrt3)\approx-0.385$.

**Закон квадратного корня (Wissel 1984).** Разложим $f(x)=x-x^3+\mu$ около $x_f$: $f'(x_f)=0$,
$f''(x_f)=-2\sqrt3$. Равновесие $x^*=x_f+\delta$ удовлетворяет $(\mu-\mu_c)+\tfrac12 f''\delta^2=0$, откуда
$\delta=\sqrt{(\mu-\mu_c)/\sqrt3}$ и, поскольку одно собственное значение мало, $\lambda_1\approx\det J/\operatorname{tr}J$:

$$
\lambda_1 \approx -\,C\sqrt{\mu-\mu_c}\quad\Longrightarrow\quad \lambda_1^2 \propto (t_c-t)\ \text{ при } \mu(t)=\mu_0-rt .
$$

Тест: `tests/test_physio.py::test_fold_location_and_sqrt_law` (отношение $\lambda_1^2/(\mu-\mu_c)$ постоянно с точностью 5 %).

---

## 2. Кислородный баланс ткани при VOT (`seprx/physio/microvascular.py`)

$$
\frac{dS}{dt}=q(t)\,(S_a-S)-m .
$$

| Фаза | $q(t)$ | Решение |
|---|---|---|
| покой | $q_0$ | $S_b=S_a-m/q_0$ |
| окклюзия | $0$ | $S=S_b-m(t-t_{occ})$ — **линейная** десатурация, наклон $=-m$ |
| неполная окклюзия | $\epsilon q_0$ | экспоненциальное приближение к $S_a-m/(\epsilon q_0)$ — **замедляющаяся** десатурация |
| сброс | $q_0(1+h\,e^{-(t-t_r)/\tau_h})$ | см. ниже (реактивная гиперемия) |

После сброса уравнение линейно с переменным коэффициентом. С
$Q(t)=\int_0^t q = q_0\big[t+h\tau_h(1-e^{-t/\tau_h})\big]$ и подстановкой $u=S-S_a$:
$\dot u=-q u - m$, откуда

$$
S(t)=S_a-(S_a-S_0)\,e^{-Q(t)}-m\,e^{-Q(t)}\!\int_0^t e^{Q(s)}ds .
$$

Численно устойчиво: $\int e^{Q(s)}ds = e^{Q_{\max}}\int e^{Q(s)-Q_{\max}}ds$.
**Скорость восстановления** $k_{rec}=q_0(1+h)$ (начальная константа реоксигенации), $\tau_{rec}=1/k_{rec}$.
Тест: `test_vot_ode_solution_matches_numerical_integration` (отклонение от прямого интегрирования < 0.2 п.п.).

**Подгонка** (`seprx/signal/vot.py`): $\theta=(\log m,\log q_0,\log h,\log\tau_h,S_a)$, метод доверительных
областей с границами. Ковариация Гаусса–Ньютона с поправкой на окрашенность остатков (эффективный объём выборки):

$$
\widehat{\operatorname{Cov}}(\theta)=\hat\sigma^2\,(J^\top J)^{-1}\,\frac{1+\rho}{1-\rho},\qquad
\operatorname{SE}(\log k_{rec})=\sqrt{g^\top \widehat{\operatorname{Cov}}\,g},\ g=(0,1,\tfrac{h}{1+h},0,0).
$$

**QC неполной окклюзии:** отношение наклонов десатурации второй и первой половины окклюзии;
при $q=0$ оно равно 1, при остаточном притоке $\approx e^{-\epsilon q_0 T/2}<1$. Порог 0.9.

---

## 3. Пассивные индикаторы и путаница с шумом (`seprx/ews/passive.py`)

OU-процесс $dx=\lambda x\,dt+\sqrt{2D}\,dW$, дискретизация $\Delta$, наблюдение $y=x+\varepsilon$, $\varepsilon\sim\mathcal N(0,s^2)$:

$$
\gamma_x(k)=\frac{D}{|\lambda|}\varphi^{k},\quad \varphi=e^{\lambda\Delta};\qquad
\gamma_y(0)=\frac{D}{|\lambda|}+s^2,\quad \gamma_y(k\ge1)=\gamma_x(k).
$$

Следствия:
- дисперсия $D/|\lambda|+s^2$ смешивает $\lambda$, $D$ и $s^2$;
- $\mathrm{ACF}_y(1)=\varphi\cdot\frac{D/|\lambda|}{D/|\lambda|+s^2}$ — без шума измерения равна $\varphi$ и **от D не зависит**;
- $\gamma_y(2)/\gamma_y(1)=\varphi$ **точно** при любых $D,s^2$ (несмещённая, но шумная оценка — `ar1_noise_robust`);
- никакая пассивная оценка не устраняет окрашенный/зависящий от состояния шум и нестационарность $\lambda$ внутри окна.

Точная ММП-оценка $(\lambda,D,s^2)$ — скалярным фильтром Калмана (`ou_mle`).
Тест: `test_gamma_ratio_is_robust_to_observation_noise`, `test_ou_mle`.

---

## 4. Информация Фишера: пассивное против активного (`seprx/ews/fisher.py`)

**Пассивно** (приближение Уиттла, $n$ стационарных отсчётов):

$$
S(\omega)=\frac{q}{1-2\varphi\cos\omega+\varphi^2}+s^2,\quad q=\frac{D}{|\lambda|}(1-\varphi^2),\qquad
I_{ij}=\frac{n}{4\pi}\int_{-\pi}^{\pi}\partial_i\log S\;\partial_j\log S\;d\omega ,
$$

с мешающими параметрами $(D,s^2)$; $\operatorname{CRLB}(\lambda)=[I^{-1}]_{\lambda\lambda}$. Без шума измерения это
классическое $\operatorname{var}\hat\varphi=(1-\varphi^2)/n$, то есть

$$
\frac{\operatorname{sd}(\hat\lambda)}{|\lambda|}\approx\sqrt{\frac{2}{|\lambda|\,T}}\quad(|\lambda|\Delta\ll1),
$$

— **относительная** ошибка растёт при $\lambda\to0$ при фиксированном окне $T$: пассивная оценка деградирует там, где нужна.
Тест: `test_whittle_matches_ar1_closed_form` (совпадение до $10^{-3}$).

**Активно** (одна проба амплитуды $A$, окно $W$): отклик гауссов,

$$
\mu_k=A e^{\lambda t_k},\qquad \Sigma=\frac{D}{|\lambda|}\varphi^{|i-j|}+s^2 I,\qquad
I_{ij}=\partial_i\mu^\top\Sigma^{-1}\partial_j\mu+\tfrac12\operatorname{tr}\!\big(\Sigma^{-1}\partial_i\Sigma\,\Sigma^{-1}\partial_j\Sigma\big)
$$

по $\theta=(A,\lambda,D,s^2)$. Первое слагаемое $\propto A^2$ — **управляется экспериментатором**; второе — пассивная
информация в том же окне. Результаты: [06_results.md](06_results.md) §1.

---

## 5. Осциллометрия (`seprx/physio/oscillometry.py`, `firmware/.../oscillometry.cpp`)

Огибающая амплитуд пульсаций давления в манжете — асимметричная гауссиана
$a(P)=a_{\max}\exp(-((P-\mathrm{MAP})/w_{\pm})^2)$; САД — точка на верхней ветви, где $a=0.55\,a_{\max}$,
ДАД — на нижней, где $a=0.85\,a_{\max}$. Офлайн: МНК-подгонка огибающей. Онлайн (прошивка): каскад биквадов
0.5–5 Гц, детектор пиков с рефрактерностью 0.33 с, скользящее среднее по 3 ударам, **центрированное по давлению
среднего удара**, подтверждение вторым ударом, интерполяция точки первого пересечения.

---

## 6. Байесовский прогноз срыва по закону квадратного корня (`seprx/ews/tipping.py`)

Нормированная скорость $r_i=k_i/\bar k_{\text{base}}$. Модель при заданном $t_c$:

$$
r_i=a+b\sqrt{(t_c-t_i)_+}+e_i,\qquad e_i\sim\mathcal N(0,v_i),\quad v_i=(r_i\,\mathrm{SE}(\log k_i))^2+\sigma_{\text{phys}}^2,
\qquad (a,b)\sim\mathcal N(m_0,S_0).
$$

При фиксированном $t_c$ модель линейна по $(a,b)$, поэтому маргинальное правдоподобие закрытое:

$$
\log p(r\mid t_c)=\log\mathcal N\big(r;\,G m_0,\;V+G S_0G^\top\big),
$$

вычисляемое через тождество Вудбери за $O(n)$: $P=S_0^{-1}+G^\top V^{-1}G$,
$r^\top\Sigma^{-1}r=\tilde r^\top V^{-1}\tilde r-(G^\top V^{-1}\tilde r)^\top P^{-1}(G^\top V^{-1}\tilde r)$,
$\log|\Sigma|=\log|V|+\log|S_0|+\log|P|$.
Апостериорное по сетке $t_c$ плюс конкурирующая модель «нет срыва» $r=a+b(t-t_{now})$ с узким априорным наклоном:

$$
p(t_c\mid r)\propto p(t_c)\,p(r\mid t_c),\qquad P(\text{срыв за }H)=\sum_{t_c\le t_{now}+H}p(t_c\mid r).
$$

**Байес-фактор гипотез** $\log BF=\log p(r\mid\text{семейство }\sqrt{\ })-\log p(r\mid\text{линейный спад})$,
где первое — среднее правдоподобие по сетке $t_c$. Тесты: `test_tipping_posterior_*`, `test_bayes_factor_*`.

---

## 7. Тревога с бюджетом ложных срабатываний (`seprx/ews/cusum.py`)

**Иерархическая базовая линия:** $\beta\sim\mathcal N(m_{pop},s_{pop}^2)$, $y_i\mid\beta\sim\mathcal N(\beta,s_w^2)$.
**Самостартующий CUSUM:** прогнозные (прекв.) остатки

$$
z_n=\frac{y_n-m_{n-1}}{\sqrt{s_w^2+v_{n-1}}}
$$

в контрольном режиме — н.о.р. $\mathcal N(0,1)$ (это инновации фильтра Калмана), поэтому калибровка точна.
Обновление базы винзоризовано ($|z|\le2.5$) и замораживается после 12 тестов (корреляция остатков после
заморозки $\approx v/(s_w^2+v)\approx1/13$). $S_t=\max(0,S_{t-1}+z_t-k)$, тревога при $S_t>h$.

**Метод Брука–Эванса.** Дискретизуем $[0,h]$ на $m$ состояний с шагом $w=2h/(2m-1)$; переходная матрица
$R_{ij}=\Phi(c_j+\tfrac w2-c_i+k-\delta)-\Phi(c_j-\tfrac w2-c_i+k-\delta)$. Тогда

$$
\mathrm{ARL}=e_0^\top(I-R)^{-1}\mathbf 1,\qquad P(\mathrm{RL}\le n)=1-e_0^\top R^n\mathbf 1 .
$$

$h$ выбирается бисекцией: $P(\text{ложная тревога за 168 тестов})\le 0.2$ → $h=4.77$, ARL₀ = 734, ARL при сдвиге 2σ = 3.9 теста.
Тест: совпадение с Монте-Карло до 8 %.

---

## 8. Адаптивное зондирование (`seprx/ews/adaptive.py`)

Прогнозное распределение нового измерения — смесь гауссиан по гипотезам $j$ (узлы $t_c$ + «нет срыва»):
$p(y)=\sum_j w_j\mathcal N(y;\mu_j,v_j)$. Ожидаемый прирост информации о событии $E_H=\{t_c\le t+H\}$:

$$
\mathrm{EIG}=H_b(P)-\mathbb E_{y}\big[H_b(P'(y))\big],\qquad
P'(y)=\frac{\sum_{j\in E_H}w_j\mathcal N(y;\mu_j,v_j)}{p(y)} ,
$$

Монте-Карло по $y$. Политика: окклюзия, если $P\ge p_{\text{watch}}$, или $\mathrm{EIG}\ge\varepsilon$, или прошло ≥ 4 ч.

---

## 9. DMD / Купман (`seprx/koopman/dmd.py`)

Точная DMD: $X=U\Sigma V^*$, $\tilde A=U_r^*X'V_r\Sigma_r^{-1}$, $\tilde AW=W\Lambda$, $\Phi=X'V_r\Sigma_r^{-1}W$,
$\omega=\log\Lambda/\Delta t$. Ганкелева DMD = метод Прони для сумм экспонент (восстановление после VOT).
DMD с управлением: $X'=AX+BU$ через SVD расширенной матрицы $[X;U]$. Ранг — оптимальный жёсткий порог
Гавиша–Донохо $\tau=\omega(\beta)\,\mathrm{median}(\sigma_i)$, $\omega(\beta)\approx0.56\beta^3-0.95\beta^2+1.82\beta+1.43$.

**Проверка согласованности.** DMD на зашумлённых данных смещена, поэтому сравнивать её с моделью «в лоб» нельзя
(в первой версии это давало 94 % ложных флагов). Правильно — **параметрический бутстрэп**: та же DMD применяется
к 40 репликам «модель + AR(1)-шум остатков», и $z=(\omega_{\text{obs}}-\bar\omega_{\text{rep}})/\mathrm{sd}(\omega_{\text{rep}})$.
После исправления: ложные флаги 1–3 %, медиана $|z|\approx0.6$ (для $\mathcal N(0,1)$ ожидается 0.67).

---

## 10. Конформное предсказание (`seprx/conformal/`)

Сплит-конформный квантиль $\hat q=\mathrm{Quantile}\big(\{s_i\},\lceil(n+1)(1-\alpha)\rceil/n\big)$ гарантирует
$P(Y\in C(X))\ge1-\alpha$ при перестановочности. Оценки: LAC $1-p_y$; APS
$\sum_{c:p_c>p_y}p_c+U p_y$. **Мондриан по классу**: отдельный квантиль на каждый эндотип → покрытие внутри
каждого эндотипа (важно: ошибки MALS↔иммунопаралич ведут к препаратам противоположного действия).
Правило безопасности: множество содержит и MALS, и иммунопаралич → «DISCORDANT, для выбора препарата не использовать».
CQR для интервалов времени до срыва: $E_i=\max(\hat q_{lo}-y_i,\,y_i-\hat q_{hi})$.

---

## 11. Оптика NIRS (`seprx/physio/nirs.py`)

Диффузное отражение полубесконечной среды (Farrell et al. 1992) — прямая модель. Обратная — SRS:

$$
\frac{\partial A}{\partial\rho}\approx\frac1{\ln10}\Big(\sqrt{3\mu_a\mu_s'}+\frac2\rho\Big)\ \Rightarrow\
k\mu_a(\lambda)=\frac{\big(\ln10\,\partial A/\partial\rho-2/\rho\big)^2}{3(1-h\lambda)},
$$

затем 2×2 система с коэффициентами экстинкции (Prahl) → $\mathrm{StO_2}=c_{HbO_2}/(c_{HbO_2}+c_{HHb})$, не зависящая от
масштаба рассеяния $k$. Для изменений — модифицированный закон Бера–Ламберта с DPF.

---

## 12. Латентное нейро-SDE (`seprx/ml/latent_sde.py`)

Априорная модель: $dz=f_\theta(z,u_t,w)\,dt+g_\theta\,dW_t$, $y_t\sim\mathcal N(Cz_t+d,\sigma^2)$, $w$ — статический
латентный вектор цикла. Апостериорная: тот же коэффициент диффузии, дрейф $h_\phi(z,u,w,c_t)$. По Гирсанову

$$
\mathrm{ELBO}=\mathbb E_q\Big[\sum_t\log p(y_t\mid z_t)\Big]-\mathbb E_q\!\int_0^T\tfrac12\Big\|\frac{h_\phi-f_\theta}{g_\theta}\Big\|^2dt
-\mathrm{KL}(q(z_0)\|p)-\mathrm{KL}(q(w)\|p).
$$

Считывание: $\lambda_1(\hat x_t)=\max\operatorname{Re}\operatorname{eig}\,\partial f_\theta/\partial z$ вдоль апостериорной траектории
в окне $[t_r+2,\,t_r+30]$ с, медиана. Онлайн-оценка состояния — бутстрэп-фильтр частиц с систематическим
перевыбором по ESS (`seprx/filtering/particle.py`; тест сравнивает с фильтром Калмана).
