# Worked inference

For observation $o$, compute the unnormalized weights $w_s=D_s A_{os}$ and normalize with $q(s)=w_s/\sum_jw_j$. The smooth-text observation gives $(0.34,0.15)$ and $q=(0.6939,0.3061)$ after rounding. The noisy-text observation gives $(0.06,0.45)$ and $q=(0.1176,0.8824)$ after rounding. Each calculation is directly replayable from the model declaration [@perception-model].

The exercise puts a state space, an observation space, and the rule relating them on the page at the same time. It offers analogies between typed variables and objects, and between documented connections and morphisms. The declaration does not supply categorical identities, composition, or associativity. Learners can locate where their proposed mapping needs extra definitions by naming which of those laws they would have to supply [@map-exercise].

## Supplying a stochastic interpretation

Take finite nonempty sets as objects. A morphism from one set to another assigns a probability distribution on the target to each source element. Write these distributions as columns of a matrix. The identity places unit probability on the input itself. Matrix multiplication composes these channels. Multiplication preserves nonnegativity and column sums, and associativity follows by rearranging finite sums. These choices supply a mathematical interpretation of the two sets in this exercise. A general translation of GNN programs would require a separate construction.

Let $A$ send a state to a reading and write $m=AD$. Then $m=(49/100,51/100)$. The reverse channel $R$ is determined here by the joint distribution:

$$
R_{so}= D_s A_{os}/m_o, \qquad
R=\begin{pmatrix}34/49 & 2/17 \\ 15/49 & 15/17\end{pmatrix}.
$$ {#eq:bayes-reverse-channel}

Each column sums to one. The equality $R_{so}m_o=D_s A_{os}$ also gives $Rm=D$. A change in prior changes this reverse channel. With equal prior masses and the same likelihoods, a smooth reading gives rooted probability $(17/20)/(17/20+1/4)=17/22$, compared with $34/49$ above. The forward channel alone cannot determine these posteriors.

Both observations have positive mass. If one had zero mass, its reverse column would need an extra convention.

## A round trip preserves a prior, yet forgets the input

Draw a reading and then draw another state using its reverse column. The resulting channel is

$$
K=RA=\frac{1}{833}\begin{pmatrix}506&218\\327&615\end{pmatrix}.
$$ {#eq:round-trip-kernel}

The off-diagonal entries exclude an identity map. Nevertheless $KD=D$, and $D_s K_{ts}=D_t K_{st}$ because both sides equal $\sum_o D_s D_t A_{os} A_{ot}/m_o$. The original prior is stationary.

Let $x$ be the probability of a rooted state in a test distribution. Hold $R$ fixed at its original value. One application takes $x$ to $x'=(218+288x)/833$. Subtracting the fixed point gives

$$
x'-\frac{2}{5}=(288/833)(x-\frac{2}{5}).
$$ {#eq:round-trip-contraction}

After $n$ steps the initial signed deviation is multiplied by $(288/833)^n$. Recomputing the reverse channel at each new prior would instead preserve that prior on every step. This contrast separates two different experiments. The round trip is a mathematical construction, distinct from the study actions encoded in the original transition tensor.
