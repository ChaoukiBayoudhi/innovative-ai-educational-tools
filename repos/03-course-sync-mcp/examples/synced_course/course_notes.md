<!-- @anchor: eq-attention role=notes source -->
Scaled dot-product attention is computed using Django 6.1.3 docs example:
$$\text{Attn}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$
<!-- @end-anchor: eq-attention -->

<!-- @anchor: term:backpropagation role=notes source -->
Backpropagation computes gradients via the chain rule.
<!-- @end-anchor: term:backpropagation -->
