# A small language model that learns one character at a time

This project trains a program to continue a piece of text. You give it a file of writing. It reads that file character by character, and it adjusts a large pile of numbers until it gets better at guessing the character that comes next. After training, you hand it a short prompt and it keeps guessing, appending one character at a time. That loop — guess the next piece, add it on, guess again — is the mechanism behind text-generating models. Here the piece is a single character, and the model is small enough to train on a laptop and read in an afternoon.

The practice file, `data/sample.txt`, is a short fictional harbor log written for this project. The model can only pick up habits that are actually in the file you train on. With this file it can learn names, the shape of a log line, and a little local phrasing. It will not become a general writing system. The value of the run is watching the guess get less wrong, and seeing which part of the code is responsible.

## How to run it

The commands use Python 3.12, which has PyTorch builds. Run them from this directory.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python train.py
python generate.py --prompt "Mira opened" --length 400
```

`train.py` prints a baseline loss before it changes any numbers, then prints the loss every few steps. When the run finishes it writes two files under `checkpoints/` and prints a short sample. A new training run replaces those files. Copy the folder aside if you want to keep an older run.

`generate.py` loads `checkpoints/best.pt` and continues the prompt. `--temperature 0` always picks the highest-scoring character. `--top-k 0` lets every character compete. The device is chosen automatically: CUDA if it is present, otherwise Apple's MPS backend, otherwise the CPU. Pass `--device cpu` to force the CPU.

Two presets are built in. `laptop` is the default. `tiny` is a smaller, shorter run for a first look.

```bash
python train.py --preset tiny
python train.py --data path/to/your.txt --steps 2000
```

Your own file should be UTF-8 text. More text, and more steps, are what make the continuations more coherent. The table below is the starting point, not a limit.

| Preset | Blocks | Heads | Vector width | Memory | Batch | Steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| tiny | 2 | 2 | 64 | 32 characters | 16 | 300 |
| laptop | 4 | 4 | 128 | 64 characters | 32 | 800 |

Any of those can be overridden on the command line, for example `--n-layer 6` or `--block-size 128`. The vector width must divide evenly by the number of heads.

On the practice file, a 300-step tiny run on Apple's GPU backend started at a loss of about 4.00 (the uniform baseline printed for this alphabet is 3.989) and finished near 2.06 on both the training stretch and the held-out tail. The sample still drifts, and scraps of real words start showing up. Fifty steps of the laptop preset, on the same machine, moved the loss from about 4.01 to about 2.37. At that pace the default 800 steps is a short run, on the order of a minute or two, followed by a short sample. A CPU-only run takes longer. The loss falling below the baseline is the sign that the updates are working. Coherent paragraphs need more text than the harbor log contains.

## The algorithms, by name

Each of these is explained in the sections below. The names are here so you can match them to the code.

- **Character tokenization.** Each character becomes an integer id.
- **Next-character prediction.** The training target at every position is the character one step to the right.
- **Learned embeddings.** Character ids and positions are rows in tables of numbers that training is allowed to change.
- **Causal multi-head self-attention.** Each position builds a new vector by mixing earlier positions. Several mixes run in parallel. Future positions are hidden.
- **Position-wise feed-forward layer.** After the mix, each position is processed on its own by a small two-layer network with a GELU nonlinearity.
- **Residual connections.** Each of those two stages adds its result onto the vector it received, rather than replacing it.
- **Layer normalization.** Vectors are rescaled to a steady size before each stage.
- **Dropout.** During training, random entries are zeroed so the model cannot lean on one path.
- **Cross-entropy loss.** One number that says how much probability the model assigned to the correct next character.
- **Backpropagation.** PyTorch computes the slope of that loss for every stored number.
- **AdamW.** The update rule. It keeps running averages of the slopes and gently pulls large weight matrices toward zero.
- **Gradient clipping.** If a step would be enormous, it is scaled down.
- **Minibatch training.** Each step uses several random windows, and the loss is their average.
- **Held-out validation.** A tail of the file is never used for updates. It is only scored, so you can see memorization.
- **Temperature and top-k sampling.** At generation time the scores are turned into probabilities and one character is drawn. Temperature and top-k change how sharp that draw is.

## How the files divide the work

| File | What it owns |
| --- | --- |
| `tokenizer.py` | The alphabet, and the conversion between characters and ids |
| `data.py` | Reading the file, cutting a held-out tail, drawing random windows |
| `model.py` | The network, the loss, and the loop that appends new characters |
| `config.py` | The shape of the network, and the two presets |
| `train.py` | The learning loop: forward, backward, update, evaluate, save |
| `generate.py` | Loading a checkpoint and writing a continuation |
| `data/sample.txt` | The practice text |

A good reading order is `tokenizer.py`, then `data.py`, then `model.py`, then the loop in `train.py`, then `generate.py`. The rest of this document follows that order.

## The whole loop in one pass

1. Read the file as one long string.
2. List the distinct characters and give each a number.
3. Replace the string with a list of those numbers.
4. Hold back the last 10 percent of the list. Training never draws windows from that tail.
5. Over and over, draw a handful of short windows from the training stretch.
6. Ask the network, at every position in every window, which character comes next.
7. Compare the answer with the real next character and produce one loss number.
8. Compute how every stored number in the network contributed to that loss, then nudge them.
9. Every so often, score the training stretch and the held-out tail with the nudging turned off, and save the network.
10. To write, start from a prompt and repeat: score the next character, pick one, append it.

Training leaves the Python fixed. The code is a recipe of multiplies, adds, lookups, and a couple of simple curved functions. The thing that changes is the collection of numeric **parameters** inside the recipe. A parameter is a number the program stored so that training can edit it. With the practice file's 54-character alphabet, the tiny preset has 109,110 parameters and the laptop preset has 815,414. A large commercial text model has billions. The recipe is the same kind of recipe.

## Characters become numbers

A neural net of this kind consumes numbers, and it consumes them in fixed-size lists. A character is not a number yet. The tokenizer makes the smallest possible conversion: it builds the set of characters that occur in the file, sorts them, and numbers them from zero.

If the file contained only `abca`, the alphabet would be `a`, `b`, `c` and the string would become the ids `0, 1, 2, 0`. Space, newline, digits, and punctuation each get an id too, because they are characters in the file. `train.py` prints the first few characters beside their ids before learning starts, so you can see the mapping from the run you actually launched.

The integer is a row number. A larger id does not mean a larger character. The embedding table, described below, is what turns a row number into a list of meaningful numbers. Those numbers start random and become meaningful only because training needs them to.

Fitting the alphabet on the whole file, including the held-out tail, is a deliberate choice. For characters the alphabet is shared anyway: a letter that shows up late is still the same letter. The split hides later *sequences* from training. It does not try to hide later letters.

A prompt passed to `generate.py` may only use characters from that alphabet. An unseen character has no row, so encoding stops with an error rather than inventing an id.

Calling each character a **token** is the general name for "one item in the sequence." In other systems a token is often a chunk of a word. Here a token is one character. That choice keeps the alphabet tiny, often a few dozen rows, and it means the model has to learn spelling as a habit across several steps. The word `Mira` is four prediction problems in a row, not one stored symbol.

## Windows, and a target that is just the input shifted over

The model does not see the whole file at once. It sees a window of `block_size` characters. That number is also its memory: while it is guessing the next character, it can use only the characters inside the current window. With the laptop preset that memory is 64 characters. Anything older has slid out of view. Raising `block_size` gives a longer memory, makes each step slower, and requires a new training run, because the position table has exactly that many rows.

Inside one window the model guesses the next character at **every** position, and the loss averages all of those guesses. The target row is the same stretch moved one character toward the end of the file. `data.py` builds both rows from `block_size + 1` characters:

```text
characters:  M i r a   o p e n e d
input:       M i r a   o p e n e
target:      i r a   o p e n e d
```

At the `M`, the correct answer is `i`. At the first `e` of a longer word, the correct answer is whatever actually followed it in the file. One window is therefore many training examples that share their computation. This is why the code asks for `block_size + 1` characters of room when it checks that the file is long enough.

A **batch** is several windows stacked together. The laptop preset uses 32. The loss for the step is the average over every position in every window. Averaging makes one weird window less able to yank the parameters around.

The tensors you will see in the code have these shapes:

| Tensor | Shape | Meaning |
| --- | --- | --- |
| input ids | `(batch, block_size)` | character ids |
| after embedding | `(batch, block_size, n_embd)` | a vector at each position |
| scores | `(batch, block_size, vocab_size)` | one score per possible next character, at each position |

`n_embd` is the vector width. Laptop uses 128. Every character in the window is represented by 128 numbers, and almost every layer either preserves that width or returns to it.

Windows are drawn at random with replacement. This script does not march through the file from start to finish and call that an epoch. Some stretches are seen several times in one run, and a short run can miss others. On a small file, repeats are expected. They are also how a small model ends up echoing the file.

## A linear layer, since almost everything is one

Take a vector of 4 numbers and suppose you want 3 numbers out. A **linear layer** stores a weight matrix of shape `(3, 4)` and a bias vector of length 3. Each output number is a weighted sum of all 4 inputs, plus its bias. That is 15 parameters. The layer does not look at neighboring positions. It looks at the entries of one vector.

"The model learned something" means those weights and biases were edited until the weighted sums became useful for the next-character guess. The same definition covers the bigger matrices in this network. `query`, `key`, `value`, the feed-forward layers, and the final score layer are all linear layers. The embedding tables are the one other kind of stored parameter: a row you index, rather than a matrix you multiply.

Weights start as small random numbers drawn from a narrow bell curve (standard deviation 0.02). Starting at zero would make every character identical and every attention head identical, and symmetry like that gives training nothing to break apart. Small random values also keep the first scores from being huge.

## Embeddings: a table the model is allowed to edit

The **token embedding** is a table with one row per character and `n_embd` columns. Character id 7 contributes row 7. At the start, row 7 is noise. Training moves it. Characters that play a similar role in the file can end up with rows that point in similar directions, because that makes the later layers' job easier. Nothing in the code forces "vowels live near each other." If it happens, it happens because it lowered the loss.

Looking up row 7 is the same result as building a vector that is zero everywhere except a 1 in slot 7 and multiplying that vector by the table. The code does the lookup, which is what `nn.Embedding` is.

The **position embedding** is a second table, with one row per slot in the window. Row 0 is "I am the first character of this window." Row 63, on the laptop preset, is "I am the last." The model adds the position row to the character row, entry by entry. After that addition, an `a` at the start of the window and an `a` at the end are different vectors. Without the position table, the rest of the network would see a bag of character vectors with no order, and attention would have to recover order from scratch. Giving it an explicit position vector is the simpler arrangement.

There is no bias on an embedding. It is only a table of rows.

## One block, then a stack of them

After the two embeddings are added, dropout (explained later) is applied, and the vector goes through `n_layer` copies of the same structure. Laptop stacks 4. Each copy is a **transformer block**:

```text
incoming vector
    -> layer norm -> causal self-attention -> add back onto the incoming vector
    -> layer norm -> feed-forward          -> add back onto that result
    -> hand to the next block
```

The two additions are the residual connections. The vector at each position is a running summary. Attention and the feed-forward layer each propose a change, and the change is added on. The summary is not thrown away. A path that skips the heavy math also gives the slope, during backpropagation, a direct route back to earlier layers. Deep stacks train more reliably with that route present.

The code writes it as:

```python
x = x + self.attn(self.norm1(x))
x = x + self.ff(self.norm2(x))
```

The output projections of attention and of the feed-forward layer are initialized smaller than the other matrices, by a factor of `1 / sqrt(2 * n_layer)`. Both of those projections write onto the running summary. With several blocks, those writes stack. Starting them quiet means the summary changes only a little on the first step. Training can grow the writes if that helps.

After the last block, one more layer norm runs, and a final linear layer turns each vector of width `n_embd` into `vocab_size` scores.

## Attention: deciding which earlier characters matter

At a given position the model has a vector, the summary so far. Attention lets that position collect information from earlier positions. It does this with three linear layers named **query**, **key**, and **value**. All three read the same summary and produce three new vectors.

- The query is "what I am looking for."
- The key is "what I contain, as a label other positions can match against."
- The value is "what I will hand over if someone matches me."

The match score between position `i` and an earlier position `j` is the dot product of `i`'s query and `j`'s key: multiply matching entries and add them up. A large positive score means the two vectors point the same way. The scores are then turned into weights that are positive and add up to 1, using the softmax described in the loss section. The output at `i` is the weighted sum of the value vectors. Positions with a high weight contribute most of their value. Positions with a weight near zero contribute almost nothing.

In symbols, with `d` standing for the width of one head:

```text
score(i, j)  = dot(query_i, key_j) / sqrt(d)
weight(i, j) = exp(score(i, j)) / sum of exp(score(i, j)) over allowed j
output_i     = sum of weight(i, j) * value_j over allowed j
```

"Allowed" matters. The **causal mask** sets the score of every future position to negative infinity before the softmax. A weight computed from negative infinity is zero. Position `i` may look at positions `0` through `i`, and at nothing later. The diagonal is allowed, so a position can always see itself. This is what makes the model honest as a next-character predictor. If position `i` could see position `i + 1`, it could read the answer off the input and the loss would fall to zero without learning any pattern in the text.

The mask is a triangle of booleans created with `torch.tril` and stored as a buffer on the module. A buffer moves to the GPU or to MPS with the rest of the module, and it is not a parameter: training does not edit it.

### Why the score is divided by the square root of the head width

A dot product adds one product per entry. A wider vector means more additions, so a larger typical magnitude, even when every entry is ordinary noise. Softmax of a very large score puts almost all of the weight on a single position and almost none on the others. At the start of training that peak would be accidental, and the gradients that come back through a peak that sharp are awkward. Dividing by `sqrt(d)` puts the scores back in a moderate range while the weights are still random. `d` is the head width, not the full vector width.

### Several heads

The vector of width `n_embd` is split into `n_head` equal slices. Laptop uses 4 heads of 32 numbers. Each head has its own slice of the query, key, and value, and runs the attention recipe on its own. The head outputs are concatenated back into a vector of width `n_embd`, then mixed by the output linear layer so the heads can combine.

The code does not assign jobs to heads. A head is just an independent mix, with its own parameters. If the file rewards it, one head can end up focusing on the previous few characters while another looks back toward the start of the line, because the weekday lives there. A different file would reward different habits. You can see the weights in `CausalSelfAttention.forward`: the tensor named `weights` has shape `(batch, heads, time, time)`. Row `i` of the last two dimensions is the distribution over positions that position `i` decided to read.

## The feed-forward layer

Attention moves information between positions. The feed-forward layer then thinks about each position alone. It expands the vector from `n_embd` to `4 * n_embd`, applies **GELU**, projects back to `n_embd`, and applies dropout.

The expansion gives the layer room to build intermediate features that do not all have to fit in the original width. The projection squeezes the result back so the next block still receives a vector of the same width. The factor of 4 is a convention that works well in this kind of model. It is a setting, not a law, and it is fixed in `FeedForward`.

GELU is a smooth gate. Large positive numbers mostly pass through, numbers near zero are shrunk, and negative numbers are pushed toward zero. Because the curve is smooth, a small change in the input makes a small change in the output, which is what backpropagation needs in order to assign a slope. The gate lets the layer turn a feature off.

## Layer normalization

Before attention, and again before the feed-forward layer, **layer norm** rescales the vector at each position. It subtracts the average of the entries, divides by their spread, then multiplies by a learned scale and adds a learned shift. One scale and one shift are stored per entry of the vector.

The first part — center, then divide by the spread — keeps the entries in a similar numeric range from layer to layer. The learned scale and shift let the network undo that, per entry, if an un-normalized size was actually useful. Putting the norm *before* each stage, which this model does, keeps the values that enter attention and the feed-forward layer well behaved. The residual path still carries the un-normalized summary around them.

## Dropout

**Dropout** zeros a random fraction of the entries on each training step. The fraction here is `dropout`, default 0.1, so each entry has a 10 percent chance of being cleared. PyTorch scales the survivors up so the typical magnitude stays the same. The zeros are a different random set every step.

The point is to stop the network from depending on one precise entry always being present. It has to keep enough signal spread around that a few missing entries still leave a usable summary. Dropout is applied to the embedding sum, to the attention weights, to the attention output, and to the feed-forward output.

During evaluation and during generation, dropout is off. Every entry contributes. `model.eval()` switches to that mode, and `model.train()` switches back. The validation measurement in `train.py` uses eval mode so the score is not randomly worsened. `generate` switches to eval mode for the duration of the sample and then restores whatever mode it found.

## From scores to a loss

The final linear layer produces one score per character in the alphabet, at every position. These scores are often called **logits**. They can be any real number. A bigger score means the model currently prefers that character. The layer has a bias, one number per character. That bias is a preference that does not depend on context. If `e` is common in the file, its bias can sit a little higher than `q`'s, and the rest of the vector then pushes individual scores up or down from there.

To talk about probability, the scores go through **softmax**. Subtracting or adding a constant to every score would not change the result, so only the differences matter. Softmax exponentiates every score and divides by the sum, which forces the results to be positive and to add up to 1.

A small alphabet of three characters, with scores 2.0, 1.0, and 0.1:

| Character | Score | exp(score) | Probability |
| --- | ---: | ---: | ---: |
| a | 2.0 | 7.39 | 0.66 |
| b | 1.0 | 2.72 | 0.24 |
| c | 0.1 | 1.11 | 0.10 |

The sum of the exponentials is about 11.22, and each probability is the exponential divided by that sum.

The **cross-entropy loss** looks only at the probability of the correct character. The loss is the negative natural logarithm of that probability.

- Probability 1 gives loss 0. The model was certain, and it was right.
- Probability 0.1 gives loss about 2.3.
- A model that assigns every character the same probability `1 / V` gives loss `log(V)`, where `log` is the natural logarithm and `V` is the alphabet size.

`train.py` prints that last number at startup. Call it the uniform baseline. The first measured loss should land near it, because the parameters are still random. If training is working, the printed loss falls below that baseline: the model is less surprised by the character that actually comes next. A loss of 2.0 means the correct character received probability about `exp(-2)`, roughly 0.14. For an alphabet of 40 characters the uniform guess is only 0.025, so 0.14 is real progress and still far from certainty.

PyTorch's `cross_entropy` applies the log-softmax itself, in a numerically careful way, which is why `forward` passes it the raw scores and the integer ids of the correct characters. The loss averages over the flattened batch: every position in every window counts equally. The unit of the number is nats, because the logarithm is natural. Divide by `log(2)` if you want bits. Runs in this project are always compared in nats.

## What one training step does

The loop in `train.py` is short on purpose. For each step:

1. `make_batch` draws the windows and their shifted targets.
2. `model(inputs, targets)` runs the recipe above and returns the cross-entropy.
3. `optimizer.zero_grad()` clears the slopes stored from the previous step, so they are not added onto the new ones.
4. `loss.backward()` fills in a slope for every parameter.
5. `clip_grad_norm_` shrinks all the slopes together if their combined size exceeds 1.0.
6. `optimizer.step()` edits every parameter.

**Backpropagation** is how step 4 gets a slope. PyTorch records every operation of the forward pass. Walking that record backward, it multiplies the local slopes of each operation. The number stored on `parameter.grad` is the slope of the loss with respect to that parameter: the direction that would increase the loss. The optimizer moves the other way. You do not write the derivative of attention by hand. You do have to keep the forward operations differentiable, which is why the nonlinear piece is a smooth function like GELU and why softmax is used in its standard, smooth form.

The batch loss printed every 10 steps is the loss of that single batch, before the update. It jumps around. The `train` and `val` numbers printed on the evaluation lines are averages over `--eval-batches` fresh batches (8 by default), with dropout off. Those are the numbers to watch. They are still estimates, not a pass over every possible window.

### AdamW

A plain update would be `parameter = parameter - learning_rate * slope`. That works, and it is twitchy. **AdamW** replaces the raw slope with a better-behaved direction, then applies a separate pull toward zero on the large matrices.

It keeps two running averages for each parameter.

- The average of recent slopes. If the slope has pointed the same way for a while, the step keeps going that way. A single odd batch does not fully reverse it. This is the momentum term.
- The average of recent squared slopes. A parameter whose slopes are usually large gets a smaller step. A parameter whose slopes are usually tiny gets a relatively larger one. This levels the step sizes across parameters that live on different scales.

The averages remember a short recent stretch of updates. In this project the two memory settings are `betas=(0.9, 0.95)`.

The **learning rate** (default `3e-4`, which is 0.0003) scales the whole step. Smaller steps are safer and slower. Larger steps move faster until they overshoot, which shows up as a loss that jumps around or climbs.

**Weight decay** is the pull toward zero. Each step multiplies the big matrices by a hair under 1, which is the same as subtracting a tiny fraction of the parameter from itself. A weight that is not helping the loss shrinks away instead of drifting forever. AdamW applies this pull directly to the parameter, separate from the slope averages. The fraction is `--weight-decay`, default 0.01.

Decay is applied only to parameters that are matrices (2 or more dimensions): the embedding tables and the linear-layer weights. Bias vectors and the layer-norm scales and shifts are one-dimensional. Shrinking those fights their job, which is to offset and rescale, so their decay is 0.

### Gradient clipping

Sometimes one batch produces a huge slope, often early in training or right after an unlucky random window. Taking that step at face value can throw the parameters into a region where the loss is nonsense. Clipping looks at all the slopes as one long vector, measures its length, and if the length is above `--grad-clip` (default 1) it scales the whole vector down to that length. The direction stays the same. Only the size is limited.

## The held-out tail

Before any windows are drawn, `split_ids` cuts the id list into an early training stretch and a tail of about 10 percent. A window is drawn entirely inside one stretch, so none straddle the cut. Training updates use only the early stretch.

Every `--eval-interval` steps (default 50), and once before step 1, the script scores both stretches. The tail is the check on memorization. If the training loss falls and the tail loss falls with it, the model is picking up patterns that also hold later in the file. If the training loss falls and the tail loss rises, the model is storing the training stretch itself. On a short, repetitive file, that second outcome arrives eventually. It is the expected failure mode, and the two numbers are how you see it.

`checkpoints/best.pt` is the copy with the lowest tail loss seen in this run, including the untrained measurement at step 0 if nothing ever beats it. `checkpoints/latest.pt` is the most recent evaluation. The sample printed at the end of training is drawn from the best copy, which is also what `generate.py` loads by default. Each file contains the parameters, the `ModelConfig`, the alphabet, the step number, and the tail loss.

Changing `block_size`, the width, the depth, or the alphabet means the saved shapes no longer match the code. Train again rather than loading an old checkpoint into a different shape.

## Writing a continuation

`LanguageModel.generate` appends one character per loop:

1. Keep the last `block_size` characters. The earlier ones stay in the string you will print, and they no longer affect the next guess.
2. Run the model.
3. Keep the scores at the last position only. Those scores are the model's opinion about what follows the window.
4. If top-k is set, find the k-th highest score and replace every score below it with negative infinity. Those characters then get probability zero. This cuts off the long tail of unlikely characters. `--top-k 0` skips the cut.
5. If temperature is 0, pick the character with the highest score. Otherwise divide the scores by the temperature, then apply softmax, then draw one character at random with `torch.multinomial`.
6. Append the id and repeat.

Temperature rescales the scores before softmax. A temperature below 1 increases the gaps, so the largest score takes more of the probability. A temperature above 1 flattens the distribution, so lower-scoring characters are drawn more often. Using the same three scores as before, a temperature of 0.5 turns them into 4.0, 2.0, and 0.2 before softmax, and `a` becomes even more dominant. Temperature 0 is the separate "always take the max" path, because dividing by zero is not a useful limit to compute.

The draw is random, so two runs with the same prompt differ unless you pass the same `--seed`. The seed fixes the random number generator. It does not make a weakly trained model accurate. It only makes its randomness repeatable.

## What the printed text can tell you

Early in training, the sample looks close to a random draw from the alphabet, with the more common characters showing up a bit more often once the output bias has moved. As the loss drops below the uniform baseline, local habits appear: spaces in plausible places, shards of names, the rhythm of the log lines. A 64-character memory can hold a line and a little of the line before it. It cannot hold the whole week. Continuations that stay on-pattern for a sentence and then drift are what this size of model produces on this size of file.

When the training loss is far below the tail loss, the sample often starts to quote the training stretch. That is memorization, and the tail loss is the number that reports it. More original text pushes that point further out. A different file replaces the harbor log completely; the alphabet, the baseline `log(V)`, and the kinds of habits the model can learn all come from the file.

## Knobs, gathered

| Flag | What you are changing |
| --- | --- |
| `--data` | The text the habits come from |
| `--preset` | A known-good bundle of the sizes below |
| `--steps` | How many updates to run |
| `--batch-size` | Windows per update |
| `--block-size` | Memory, in characters. Also the length of each training window |
| `--n-layer` | How many transformer blocks are stacked |
| `--n-head` | Parallel attention mixes inside each block |
| `--n-embd` | Width of the summary vector at each position |
| `--dropout` | Fraction of entries zeroed during training |
| `--learning-rate` | Step size |
| `--weight-decay` | How hard the matrices are pulled toward zero |
| `--grad-clip` | Maximum length of the combined slope vector |
| `--val-fraction` | How much of the tail is held out, greater than 0 and less than 0.5 |
| `--eval-interval` | Steps between averaged train/tail measurements |
| `--temperature`, `--top-k` | How the next character is drawn at generation time |
| `--seed` | Makes the random draws repeatable |
| `--device` | `auto`, `cpu`, `cuda`, or `mps` |

Sizes that change tensor shapes (`block_size`, `n_layer`, `n_head`, `n_embd`, and the alphabet implied by `--data`) apply to a training run and to the checkpoint it writes. Generation reads them back from the checkpoint.
