# CLRS notes for this folder

This folder implements exercises from *Introduction to Algorithms* (CLRS). Each `programXXX.cpp` file is one exercise. The header of the file names the exercise, the page, and a command that runs it.

The sections below follow CLRS order. Each section explains the idea, shows a diagram, gives a small example, quotes the decisive code, and links the programs that implement it.

Longer walkthroughs already exist for a few programs:

- [program058.md](program058.md) — memoized rod cutting
- [program060.md](program060.md) — bottom-up rod cutting
- [program064.md](program064.md) — matrix-chain parenthesization
- [program072.md](program072.md) — 0-1 knapsack
- [program074.md](program074.md) — Huffman codes
- [program081.md](program081.md) — Fibonacci heaps

## Program index

| CLRS topic | Programs |
|------------|----------|
| Insertion sort, linear search | [program001.cpp](program001.cpp), [program002.cpp](program002.cpp), [program003.cpp](program003.cpp) |
| Merge sort, recursion | [program006.cpp](program006.cpp), [program007.cpp](program007.cpp), [program008.cpp](program008.cpp) |
| Bubble sort | [program009.cpp](program009.cpp), [program010.cpp](program010.cpp), [program011.cpp](program011.cpp) |
| Maximum subarray | [program012.cpp](program012.cpp), [program013.cpp](program013.cpp), [program014.cpp](program014.cpp) |
| Matrix multiply, Strassen | [program015.cpp](program015.cpp), [program016.cpp](program016.cpp), [program017.cpp](program017.cpp) |
| Randomized permute and search | [program018.cpp](program018.cpp), [program019.cpp](program019.cpp), [program020.cpp](program020.cpp), [program021.cpp](program021.cpp) |
| Heaps, heapsort, priority queues | [program023.cpp](program023.cpp), [program024.cpp](program024.cpp), [program025.cpp](program025.cpp), [program025_iterative_max_heapify.cpp](program025_iterative_max_heapify.cpp), [program026.cpp](program026.cpp) |
| Quicksort | [program028.cpp](program028.cpp), [program029.cpp](program029.cpp), [program030.cpp](program030.cpp), [program031.cpp](program031.cpp) |
| Counting, radix, bucket sort | [program032.cpp](program032.cpp), [program033.cpp](program033.cpp), [program034.cpp](program034.cpp) |
| Randomized select | [program035.cpp](program035.cpp), [program036.cpp](program036.cpp) |
| Stacks, queues, linked lists | [program037.cpp](program037.cpp), [program037_multi_pop.cpp](program037_multi_pop.cpp), [program038.cpp](program038.cpp), [program039.cpp](program039.cpp), [program040.cpp](program040.cpp), [program041.cpp](program041.cpp), [program042.cpp](program042.cpp), [program043.cpp](program043.cpp), [program044.cpp](program044.cpp), [program045.cpp](program045.cpp), [program046.cpp](program046.cpp) |
| Hash tables | [program047.cpp](program047.cpp), [program048.cpp](program048.cpp) |
| Binary search trees | [program049.cpp](program049.cpp), [program050.cpp](program050.cpp), [program051.cpp](program051.cpp), [program052.cpp](program052.cpp) |
| Red-black trees | [program053.cpp](program053.cpp) |
| AVL trees | [program054.cpp](program054.cpp) |
| Order-statistic trees, interval trees | [program055.cpp](program055.cpp), [program056.cpp](program056.cpp) |
| Dynamic programming | [program057.cpp](program057.cpp) through [program069.cpp](program069.cpp), [program072.cpp](program072.cpp), [program075.cpp](program075.cpp) |
| Greedy algorithms | [program070.cpp](program070.cpp), [program071.cpp](program071.cpp), [program073.cpp](program073.cpp), [program074.cpp](program074.cpp), [program076.cpp](program076.cpp), [program077.cpp](program077.cpp) |
| Amortized analysis | [program078.cpp](program078.cpp), [program079.cpp](program079.cpp) |
| B-trees | [program080.cpp](program080.cpp) |
| Fibonacci heaps | [program081.cpp](program081.cpp) |
| Extra dynamic-programming drills | [dp/dp01.cpp](dp/dp01.cpp), [dp/dp02.cpp](dp/dp02.cpp) |

## Recursion and divide-and-conquer

A recursive algorithm solves a problem by calling itself on smaller instances, then combining those answers. Divide-and-conquer is the usual shape:

1. Divide the input into smaller pieces.
2. Conquer each piece recursively.
3. Combine the piece answers.

The base case stops the recursion.

```mermaid
flowchart TD
    P["problem of size n"] --> D["divide"]
    D --> L["subproblem"]
    D --> R["subproblem"]
    L --> C1["solve recursively"]
    R --> C2["solve recursively"]
    C1 --> M["combine"]
    C2 --> M
    M --> A["answer"]
```

### Merge sort

Merge sort splits the array in half, sorts each half, and merges the two sorted halves.

Programs: [program006.cpp](program006.cpp), [program007.cpp](program007.cpp), [program008.cpp](program008.cpp)

```mermaid
flowchart TD
    A["3 8 2 7 1 6 4 5"] --> B["3 8 2 7"]
    A --> C["1 6 4 5"]
    B --> D["3 8"]
    B --> E["2 7"]
    C --> F["1 6"]
    C --> G["4 5"]
    D --> H["3 8"]
    E --> I["2 7"]
    F --> J["1 6"]
    G --> K["4 5"]
    H --> L["2 3 7 8"]
    I --> L
    J --> M["1 4 5 6"]
    K --> M
    L --> N["1 2 3 4 5 6 7 8"]
    M --> N
```

The recursive step in [program007.cpp](program007.cpp):

```cpp
void merge_sort(int a[], int p, int r) {
    if (p < r) {
        int q = (p + r) / 2;
        merge_sort(a, p, q);
        merge_sort(a, q + 1, r);
        merge(a, p, q, r);
    }
}
```

`merge` walks two sorted halves and always writes the smaller front value. Sentinel values `INT_MAX` make the leftover half drain without a separate end check.

Example: `echo 9 3 8 2 7 1 6 -9 4 5 | ./program007` prints the input, then `-9 1 2 3 4 5 6 7 8`.

### Maximum subarray by divide-and-conquer

The maximum-subarray problem asks for the contiguous slice with the largest sum. Divide the array at the midpoint. The answer is entirely in the left half, entirely in the right half, or crosses the midpoint.

```mermaid
flowchart LR
    subgraph left["left half"]
        L1["a_low ... a_mid"]
    end
    subgraph right["right half"]
        R1["a_mid+1 ... a_high"]
    end
    L1 --- X["crossing subarray"]
    X --- R1
```

Programs: [program013.cpp](program013.cpp) is the CLRS divide-and-conquer version, [program014.cpp](program014.cpp) is brute force, [program012.cpp](program012.cpp) is the linear scan.

The crossing scan grows left from `mid` and right from `mid + 1`, keeping the best sum on each side:

```cpp
for (i = mid; i >= low; i--) {
    sum = sum + a[i];
    if (sum > left_sum) {
        left_sum = sum;
        max_left = i;
    }
}
```

For the CLRS sample

```text
13 -3 -25 20 -3 -16 -23 18 20 -7 12 -5 -22 15 -4 7
```

the maximum subarray is `18 20 -7 12`, sum `43`.

### Recursive matrix multiply

[program016.cpp](program016.cpp) multiplies square matrices by splitting each matrix into four blocks and recursing. [program015.cpp](program015.cpp) is the ordinary triple loop. [program017.cpp](program017.cpp) is Strassen's seven-product variant.

## Heaps

A binary heap is a nearly complete binary tree stored in an array. Index `1` is the root. For a node at index `i`:

```text
PARENT(i) = i / 2
LEFT(i)   = 2i
RIGHT(i)  = 2i + 1
```

In a max-heap every parent is at least as large as its children. In a min-heap every parent is at most as large as its children.

```mermaid
flowchart TD
    A16["16"] --> B14["14"]
    A16 --> C10["10"]
    B14 --> D8["8"]
    B14 --> E7["7"]
    C10 --> F9["9"]
    C10 --> G3["3"]
    D8 --> H2["2"]
    D8 --> I4["4"]
    E7 --> J1["1"]
```

The same heap as an array:

```text
index:  1  2  3  4  5  6  7  8  9 10
value: 16 14 10  8  7  9  3  2  4  1
```

### Heapify

`max_heapify` assumes the left and right subtrees are already max-heaps. If `a[i]` is smaller than a child, it swaps with the larger child and continues downward.

Program: [program023.cpp](program023.cpp). The min-heap version is [program024.cpp](program024.cpp). An iterative heapify is [program025_iterative_max_heapify.cpp](program025_iterative_max_heapify.cpp).

```cpp
if (l <= n && a[l] > a[i]) {
    largest = l;
} else {
    largest = i;
}
if (r <= n && a[r] > a[largest]) {
    largest = r;
}
if (largest != i) {
    // swap a[i] and a[largest]
    max_heapify(a, n, largest);
}
```

`build_max_heap` calls heapify from the last internal node down to the root:

```cpp
for (int i = n / 2; i >= 1; i--) {
    max_heapify(a, n, i);
}
```

Leaves are already heaps, so the loop starts at `n / 2`.

### Heapsort and priority queues

Heapsort builds a max-heap, then repeatedly swaps the root with the last heap element, shrinks the heap, and restores the heap property. The extracted maxima fill the array from the right, so the array ends sorted.

Program: [program025.cpp](program025.cpp)

```cpp
void heapsort(int a[50], int n) {
    build_max_heap(a, n);
    for (int i = n; i >= 2; i--) {
        int tmp = a[1];
        a[1] = a[i];
        a[i] = tmp;
        max_heapify(a, i - 1, 1);
    }
}
```

Example: `echo 10 6 16 7 14 8 12 9 1 2 3 | ./program025` prints `1 2 3 6 7 8 9 12 14 16`.

A max-priority queue uses the same heap. Extract-max returns `a[1]`. Insert appends a key and bubbles it up while it is larger than its parent. Program: [program026.cpp](program026.cpp). Huffman coding uses a min-heap of trees: [program074.cpp](program074.cpp).

## Quicksort

Quicksort is divide-and-conquer, like merge sort, but the divide step does the real work. `partition` rearranges `a[p..r]` around a pivot so that every key on the left is at most the pivot and every key on the right is at least the pivot. The pivot is then in its final sorted position. The two sides are sorted recursively. There is no merge step.

```mermaid
flowchart TD
    A["a_p ... a_r"] --> P["partition around pivot"]
    P --> L["keys <= pivot"]
    P --> X["pivot in final place"]
    P --> R["keys >= pivot"]
    L --> QL["quicksort left"]
    R --> QR["quicksort right"]
    QL --> Done["sorted a_p ... a_r"]
    X --> Done
    QR --> Done
```

Programs: [program028.cpp](program028.cpp) is Lomuto partition and quicksort. [program029.cpp](program029.cpp) chooses a random pivot. [program030.cpp](program030.cpp) and [program031.cpp](program031.cpp) use Hoare partition.

### Lomuto partition

[program028.cpp](program028.cpp) uses the last element as the pivot. Index `i` is the end of the "already `<= pivot`" prefix. Index `j` scans the rest. When `a[j] <= x`, the prefix grows and that key is swapped into it. After the scan, the pivot is swapped into position `i + 1`.

```cpp
int partition(int a[], int p, int r) {
    int x = a[r];
    int i = p - 1;
    for (int j = p; j < r; j++) {
        if (a[j] <= x) {
            i++;
            int tmp = a[i];
            a[i] = a[j];
            a[j] = tmp;
        }
    }
    int tmp = a[i + 1];
    a[i + 1] = a[r];
    a[r] = tmp;
    return i + 1;
}

void quicksort(int a[], int p, int r) {
    if (p < r) {
        int q = partition(a, p, r);
        quicksort(a, p, q - 1);
        quicksort(a, q + 1, r);
    }
}
```

Example: `echo 9 3 8 2 7 1 6 -9 4 5 | ./program028`

```text
start:     3  8  2  7  1  6 -9  4  5
pivot 5
after j:   3  2  1 -9  4  6  7  8  5
place 5:   3  2  1 -9  4  5  7  8  6
```

After that first partition, `5` is in its final index. The left side `3 2 1 -9 4` and the right side `7 8 6` are sorted by the two recursive calls. The program prints `-9 1 2 3 4 5 6 7 8`.

```mermaid
flowchart LR
    subgraph left["left of pivot"]
        L["3 2 1 -9 4"]
    end
    P["5"]
    subgraph right["right of pivot"]
        R["7 8 6"]
    end
    L --- P --- R
```

Worst-case time is `Θ(n²)`, when every pivot is the smallest or largest remaining key. Average time is `Θ(n lg n)`.

### Randomized pivot

[program029.cpp](program029.cpp) swaps a random element with the last element, then runs the same partition. The random choice makes the `Θ(n²)` split unlikely for any fixed input.

```cpp
int randomized_partition(int a[], int p, int r) {
    int i = p + rand() % (r - p + 1);
    swap(a, r, i);
    return partition(a, p, r);
}
```

This version uses a strict `<` test in `partition`, so equal keys stay on the right of the pivot.

### Hoare partition

Hoare partition uses the first element as the pivot and two indices that walk toward each other. `i` moves right while keys are smaller than the pivot. `j` moves left while keys are larger. When both stop on keys that belong on the other side, those keys are swapped.

[program031.cpp](program031.cpp) is the CLRS form:

```cpp
int hoare_partition(int a[], int p, int r) {
    int x = a[p];
    int i = p - 1;
    int j = r + 1;
    while(true) {
        do { j--; } while (a[j] > x);
        do { i++; } while (a[i] < x);
        if (i < j) {
            swap(a, i, j);
        } else {
            return j;
        }
    }
}
```

The returned index `j` is not necessarily the pivot's final position. The left recursive call therefore includes `q`:

```cpp
quicksort(a, p, q);
quicksort(a, q + 1, r);
```

[program030.cpp](program030.cpp) is the same idea with the two scans written as `while` loops and with `i` and `j` stepped inward after each swap.

## Counting sort, radix sort, and bucket sort

Comparison sorts such as merge sort and quicksort have an `Ω(n lg n)` lower bound. Counting sort, radix sort, and bucket sort beat that bound by using the keys themselves as array indices or bucket numbers. They assume something about the input: a small integer range, a fixed number of digits, or values spread uniformly over an interval.

```mermaid
flowchart TD
    In["input keys"] --> C{"what is known about the keys?"}
    C -->|integers 0..k| Count["counting sort"]
    C -->|d-digit integers| Radix["radix sort: stable count on each digit"]
    C -->|values in 0,1| Bucket["bucket sort: scatter, sort each bucket, gather"]
```

### Counting sort

Counting sort assumes every key is an integer in `0..k`. It does not compare keys with each other. It counts how many times each value appears, turns those counts into ending positions, and writes each key into its place.

Program: [program032.cpp](program032.cpp)

```cpp
void counting_sort(int a[], int b[], int n, int k) {
    int c[k + 1];
    for (int i = 0; i <= k; i++) {
        c[i] = 0;
    }
    for (int j = 1; j <= n; j++) {
        c[a[j]] = c[a[j]] + 1;
    }
    for (int i = 1; i <= k; i++) {
        c[i] = c[i] + c[i - 1];
    }
    for (int j = n; j >= 1; j--) {
        b[c[a[j]]] = a[j];
        c[a[j]] = c[a[j]] - 1;
    }
}
```

The three loops mean:

1. `c[i]` = how many keys equal `i`
2. `c[i]` = how many keys are `<= i`, so `c[a[j]]` is the last output slot that may hold `a[j]`
3. walk `a` from right to left, place `a[j]` at `b[c[a[j]]]`, then decrement that count

The right-to-left walk makes the sort stable: equal keys keep their original order.

```mermaid
flowchart LR
    A["a: 2 5 3 0 2 3 0 3"] --> Cnt["counts c"]
    Cnt --> Pref["prefix: c_i += c_i-1"]
    Pref --> Place["place from the right into b"]
    Place --> B["b: 0 0 2 2 3 3 3 5"]
```

Example: `echo 8 5 2 5 3 0 2 3 0 3 | ./program032`

```text
a = 2 5 3 0 2 3 0 3
k = 5
counts:  0:2  1:0  2:2  3:3  4:0  5:1
prefix:  2 2 4 7 7 8
output:  0 0 2 2 3 3 3 5
```

After the prefix step, `c[3] = 7`, so the last `3` in `a` is written to `b[7]`. The next `3` goes to `b[6]`, and so on. Time is `Θ(n + k)`. The method is practical when `k = O(n)`.

### Radix sort

Radix sort sorts integers by one digit at a time, from the least significant digit to the most significant. Each pass must be stable. Otherwise a later digit would scramble the order already established by an earlier digit.

Program: [program033.cpp](program033.cpp). Each pass is counting sort on one decimal digit, so `k = 9`.

```cpp
for (int i = 1; i <= d; i++) {
    // count the current digit of each key
    // prefix sums over digits 0..9
    // place keys from right to left into b
    // copy b back into a
    divisor *= 10;
}
```

```mermaid
flowchart TD
    S["329 457 657 839 436 720 355"] --> D1["sort by ones digit"]
    D1 --> A1["720 355 436 457 657 329 839"]
    A1 --> D2["sort by tens digit"]
    D2 --> A2["720 329 436 839 355 457 657"]
    A2 --> D3["sort by hundreds digit"]
    D3 --> A3["329 355 436 457 657 720 839"]
```

Example: `echo 7 329 457 657 839 436 720 355 | ./program033`

| pass | digit | result |
|------|-------|--------|
| start | | `329 457 657 839 436 720 355` |
| 1 | ones | `720 355 436 457 657 329 839` |
| 2 | tens | `720 329 436 839 355 457 657` |
| 3 | hundreds | `329 355 436 457 657 720 839` |

After the ones pass, `457` and `657` stay in that order because both end in `7` and the counting pass is stable. After the tens pass, `355`, `457`, and `657` all have tens digit `5`, and they keep the order produced by the ones pass. The hundreds pass then orders those groups by the leading digit.

If each key has `d` digits and each digit has `k` possible values, radix sort runs in `Θ(d(n + k))`. With decimal digits, `k = 10`.

### Bucket sort

Bucket sort assumes the keys are real numbers spread uniformly over an interval. [program034.cpp](program034.cpp) expects values in `[0, 1]`. It creates `n` buckets, drops each key into bucket `floor(n * a[i])`, sorts each bucket with insertion sort, and concatenates the buckets.

```cpp
int bucket_index = static_cast<int>(n * a[i]);
if (bucket_index == n) {
    bucket_index = n - 1;
}
buckets[bucket_index].push_back(a[i]);
```

The extra check puts the endpoint `1.0` into the last bucket.

```mermaid
flowchart LR
    V["0.78 0.17 0.39 0.26 0.72 0.94 0.21 0.12 0.23 0.68"] --> B1["bucket 1: 0.17 0.12"]
    V --> B2["bucket 2: 0.26 0.21 0.23"]
    V --> B3["bucket 3: 0.39"]
    V --> B6["bucket 6: 0.68"]
    V --> B7["bucket 7: 0.78 0.72"]
    V --> B9["bucket 9: 0.94"]
    B1 --> S["sort each bucket, then concatenate"]
    B2 --> S
    B3 --> S
    B6 --> S
    B7 --> S
    B9 --> S
```

Example: `echo 10 0.78 0.17 0.39 0.26 0.72 0.94 0.21 0.12 0.23 0.68 | ./program034`

| bucket | values before insertion sort | after |
|--------|------------------------------|-------|
| 1 | `0.17 0.12` | `0.12 0.17` |
| 2 | `0.26 0.21 0.23` | `0.21 0.23 0.26` |
| 3 | `0.39` | `0.39` |
| 6 | `0.68` | `0.68` |
| 7 | `0.78 0.72` | `0.72 0.78` |
| 9 | `0.94` | `0.94` |

Empty buckets `0, 4, 5, 8` contribute nothing. The program prints

```text
0.12 0.17 0.21 0.23 0.26 0.39 0.68 0.72 0.78 0.94
```

If the values really are uniform, each bucket gets a constant number of keys on average, insertion sort of one bucket is cheap, and the whole sort runs in expected `Θ(n)`. If many keys fall into one bucket, that bucket dominates the running time.

## Stacks, queues, and linked lists

These structures store a dynamic set and differ in which end is cheap to change.

```mermaid
flowchart LR
    subgraph stack["stack: last in, first out"]
        S1["11"] --> S2["12"] --> S3["44 top"]
    end
    subgraph queue["queue: first in, first out"]
        QH["head 11"] --> Q2["27"] --> QT["tail 34"]
    end
    subgraph list["doubly linked list"]
        L1["33"] <--> L2["18"] <--> L3["11"]
    end
```

### Stacks

A stack inserts and deletes at the same end, the top. `push` adds a key. `pop` removes the most recently pushed key. Both are `Θ(1)`.

Program: [program037.cpp](program037.cpp). The array `s[0..n-1]` holds the stack, and `n` is the number of keys.

```cpp
void push(int s[], int &n, int x) {
    s[n] = x;
    n++;
}

int pop(int s[], int &n) {
    if (stack_empty(s, n)) {
        std::cout << "[ ERROR ] underflow";
        return 0;
    } else {
        n--;
        return s[n];
    }
}
```

`./program037` pushes `11`, `12`, and `44`, then pops `44` and `12`. The remaining stack is `11`. One more pop empties it. Popping an empty stack reports underflow.

[program037_multi_pop.cpp](program037_multi_pop.cpp) adds `multi_pop`, which pops up to `k` keys. A single multipop can cost `Θ(n)`, but a sequence of `n` push, pop, and multipop operations still costs `Θ(n)` in total, because each key is popped at most once.

[program042.cpp](program042.cpp) stores two stacks in one array. The left stack grows from index `0`. The right stack grows from index `n - 1`. They overflow only when the two tops meet.

### Queues

A queue inserts at the tail and deletes at the head. The first key enqueued is the first key dequeued.

Programs: [program038.cpp](program038.cpp), [program045.cpp](program045.cpp), [program046.cpp](program046.cpp)

The array is circular. When `head` or `tail` walks off the last slot, it wraps to `0`. One slot is left empty so that `head == tail` means empty, and a full queue is the case where advancing `tail` would meet `head`.

```cpp
void enqueue(int q[], int n, int &head, int &tail, int x) {
    q[tail] = x;
    if (tail == n - 1) {
        tail = 0;
    } else {
        tail++;
    }
}

int dequeue(int q[], int n, int &head, int &tail) {
    int x = q[head];
    if (head == n - 1) {
        head = 0;
    } else {
        head++;
    }
    return x;
}
```

`./program038` enqueues `11`, `27`, `34`, then dequeues `11`, `27`, `34`. After the queue is emptied and `0..48` are enqueued again, `head` is `3` and `tail` is `2`: the live keys wrap around the end of the array.

```text
slots:  [ 48 |  ? |  0 |  1 | ... | 47 ]
                 ^tail  ^head
```

[program038.cpp](program038.cpp) does not check overflow or underflow. [program045.cpp](program045.cpp) adds those checks and reports a full or empty queue.

### Linked lists

A linked list stores each key in a node. A singly linked node points to the next node. A doubly linked node also points to the previous node, so delete does not need a search for the predecessor.

```mermaid
flowchart LR
    H["head"] --> A["33"]
    A --> B["18"]
    B --> C["11"]
    C --> NIL["NIL"]
    C -.-> B
    B -.-> A
```

Programs: [program039.cpp](program039.cpp) and [program040.cpp](program040.cpp) are doubly linked lists. [program041.cpp](program041.cpp) is circular and uses a sentinel. [program043.cpp](program043.cpp) reverses a singly linked list. [program044.cpp](program044.cpp) stores the same doubly linked list in three arrays: `key`, `next`, and `prev`.

Insert at the front of a doubly linked list, from [program039.cpp](program039.cpp):

```cpp
void list_insert_front(DoubleLinkedList &list, Node *x) {
    x->next = list.head;
    if (list.head != NULL) {
        list.head->prev = x;
    }
    list.head = x;
    x->prev = NULL;
}
```

Delete splices the neighbors together. If the deleted node was the head, the head moves to the next node.

`./program039` inserts `11`, then `18`, then `33` at the front, so the list is `33 18 11`. Deleting `18` leaves `33 11`.

A sentinel removes the special cases for an empty list and for the ends. `nil.next` is the first real node, and `nil.prev` is the last. The list is circular: the last node points back to `nil`.

```cpp
void list_delete(DoubleLinkedList list, Node* x) {
    x->prev->next = x->next;
    x->next->prev = x->prev;
}
```

From [program041.cpp](program041.cpp). The same insert-front demo prints `33 18 11`, finds `18`, and deletes it.

[program043.cpp](program043.cpp) reverses a singly linked list by walking once and flipping each `next` pointer:

```cpp
while (x != NULL) {
    Node *z = x->next;
    x->next = y;
    y = x;
    x = z;
}
```

After the walk, `y` is the new head.

## Hash tables

A hash table stores keys in an array and uses a hash function to turn a key into a slot. Search, insert, and delete are expected `Θ(1)` when the table is not too full.

Direct addressing is the special case where the key itself is the slot index. It works only when the universe of keys is small.

Program: [program047.cpp](program047.cpp)

```cpp
Node* direct_address_seach(Node* T[], int n, int k) {
    return T[k];
}

void direct_address_insert(Node* T[], int n, Node *x) {
    T[x->key] = x;
}
```

Key `1` is stored in `T[1]`. Search for `1` reads that slot. No hash function is needed, and two keys never collide.

When the universe is large, a hash function `h(k)` maps many keys onto fewer slots. Two keys can land in the same slot. That is a collision. The two standard repairs are chaining, where each slot is a bucket of keys, and open addressing, where the table probes for another slot.

```mermaid
flowchart TD
    K["key k"] --> H["h(k)"]
    H --> C{"slot free?"}
    C -->|chaining| B["append k to the bucket at h(k)"]
    C -->|open addressing| P["probe h(k, 0), h(k, 1), h(k, 2), ..."]
```

### Buckets and chaining

In chaining, slot `j` holds a bucket: a linked list of every key whose hash is `j`. Insert puts the new key at the front of that list. Search walks only that list. Delete unlinks the node.

```mermaid
flowchart LR
    T0["T[0]"] --> A["22"]
    T1["T[1]"] --> B["88"]
    T2["T[2]"] --> NIL2["NIL"]
    T3["T[3]"] --> C["14"] --> D["3"]
    T4["T[4]"] --> E["4"]
```

If `h(k) = k mod 11`, then `14` and `3` both hash to slot `3`, so they share that bucket. Search for `3` starts at `T[3]` and walks `14`, then `3`.

The load factor is `α = n / m`, keys divided by slots. With simple uniform hashing, an unsuccessful search examines `Θ(1 + α)` keys on average. This folder has no chaining implementation. The implemented collision method is open addressing in [program048.cpp](program048.cpp).

### Open addressing and linear probing

Open addressing stores every key in the table itself. There are no buckets and no pointers. Insert examines a probe sequence until it finds an empty slot. Search follows the same sequence until it finds the key or an empty slot.

[program048.cpp](program048.cpp) uses linear probing:

```text
h'(k)    = k mod m
h(k, i)  = (h'(k) + i) mod m
```

Probe `i = 0` tries the home slot. Each later probe steps one slot to the right and wraps around the table.

```cpp
int h_prime(int k, int m) {
    return k % m;
}

int h(int k, int i, int m) {
    return (h_prime(k, m) + i) % m;
}

int hash_insert(int T[], int m, int k) {
    int i = 0;
    do {
        int j = h(k, i, m);
        if (T[j] == NIL) {
            T[j] = k;
            return j;
        } else {
            i = i + 1;
        }
    } while (i != m);
    std::cout << "[ ERROR ] hash table overflow\n";
    return -1;
}
```

Search uses the same probes. It stops at the key, at an empty slot, or after `m` probes:

```cpp
j = h(k, i, m);
if (T[j] == k) {
    return j;
}
i++;
```

`./program048` uses `m = 11` and inserts `10, 22, 31, 4, 15, 28, 17, 88, 59`:

| key | home slot `k mod 11` | probes | stored in |
|-----|----------------------|--------|-----------|
| 10 | 10 | 10 | 10 |
| 22 | 0 | 0 | 0 |
| 31 | 9 | 9 | 9 |
| 4 | 4 | 4 | 4 |
| 15 | 4 | 4, 5 | 5 |
| 28 | 6 | 6 | 6 |
| 17 | 6 | 6, 7 | 7 |
| 88 | 0 | 0, 1 | 1 |
| 59 | 4 | 4, 5, 6, 7, 8 | 8 |

The table is then:

```text
slot:  0   1   2    3    4   5   6   7   8   9  10
key:  22  88  NIL  NIL   4  15  28  17  59  31  10
```

`15` hashed to slot `4`, found `4` already there, and took slot `5`. `59` hashed to slot `4` and walked the occupied run `4..7` before finding slot `8`. That run is a cluster: linear probing makes collisions pile up in consecutive slots.

Search for `17` starts at slot `6`, sees `28`, probes slot `7`, and finds `17`. Search for `100` starts at slot `1`, walks occupied slots, and eventually meets `NIL`, so the key is absent.

The program then inserts `1` and `2` into the two remaining empty slots. The next insert, key `3`, probes the whole table and reports overflow. Open addressing needs empty slots to finish a search, so the table cannot be filled completely if searches must still be able to fail.

Linear probing is simple, but clusters grow. Quadratic probing and double hashing spread the later probes farther apart. This program implements only the linear probe sequence.

## Binary search trees

A binary search tree stores one key per node. Every key in the left subtree is smaller than the node, and every key in the right subtree is larger. An inorder walk therefore prints the keys in sorted order.

```mermaid
flowchart TD
    N15["15"] --> N6["6"]
    N15 --> N18["18"]
    N6 --> N3["3"]
    N6 --> N7["7"]
    N3 --> N2["2"]
    N3 --> N4["4"]
    N7 --> N13["13"]
    N13 --> N9["9"]
    N18 --> N17["17"]
    N18 --> N20["20"]
```

Inorder walk of that tree: `2 3 4 6 7 9 13 15 17 18 20`.

Programs: [program049.cpp](program049.cpp) builds this CLRS figure and walks it. [program050.cpp](program050.cpp), [program051.cpp](program051.cpp), and [program052.cpp](program052.cpp) insert keys and print the tree.

```cpp
void inorder_tree_walk(Node *x) {
    if (x != nullptr) {
        inorder_tree_walk(x->left);
        std::cout << x->key << " ";
        inorder_tree_walk(x->right);
    }
}
```

Search walks left or right by comparing the query with the current key. Insert walks the same path and hangs the new node where the search falls off the tree:

```cpp
while(x != nullptr) {
    y = x;
    if (z->key < x->key) {
        x = x->left;
    } else {
        x = x->right;
    }
}
```

From [program050.cpp](program050.cpp). Successor is the leftmost node of the right subtree, or the lowest ancestor for which the node is in the left subtree.

A plain BST can become a chain if keys arrive already sorted. Height is then `n - 1`, and search costs `Θ(n)`. Red-black trees and AVL trees keep the height logarithmic.

## Red-black trees

A red-black tree is a BST with one extra bit per node, red or black, and these rules:

1. Every node is red or black.
2. The root is black.
3. Every leaf sentinel is black.
4. A red node has two black children.
5. Every path from a node to a descendant leaf has the same number of black nodes.

Those rules keep the height at most `2 lg(n + 1)`.

```mermaid
flowchart TD
    B11["11 black"] --> R6["6 red"]
    B11 --> B18["18 black"]
    R6 --> B3["3 black"]
    R6 --> B8["8 black"]
    B18 --> R15["15 red"]
    B18 --> R20["20 red"]
```

Program: [program053.cpp](program053.cpp)

The tree uses a shared `nil` sentinel instead of null pointers. New nodes are inserted red, the same way a BST insert hangs a leaf. A red node under a red parent violates rule 4, so `rb_insert_fixup` repairs the colors.

```cpp
z->left = tree.nil;
z->right = tree.nil;
z->color = 1;
rb_insert_fixup(tree, z);
```

Fixup has three cases, mirrored on the left and right:

- Uncle is red: recolor parent and uncle black, grandparent red, and continue from the grandparent.
- Uncle is black and the new node is an inner grandchild: rotate the parent so the violation becomes a straight line.
- Uncle is black and the new node is an outer grandchild: recolor and rotate the grandparent.

A left rotation moves `x` down and its right child `y` up, preserving BST order:

```mermaid
flowchart TD
    subgraph before["before LEFT-ROTATE on x"]
        X1["x"] --> A1["α"]
        X1 --> Y1["y"]
        Y1 --> B1["β"]
        Y1 --> C1["γ"]
    end
    subgraph after["after"]
        Y2["y"] --> X2["x"]
        Y2 --> C2["γ"]
        X2 --> A2["α"]
        X2 --> B2["β"]
    end
```

```cpp
Node *y = x->right;
x->right = y->left;
if (y->left != tree.nil) {
    y->left->parent = x;
}
y->parent = x->parent;
// ...
y->left = x;
x->parent = y;
```

Delete is the BST delete plus `rb_delete_fixup` when the removed or moved node was black. The fixup restores the black-height invariant by recoloring and rotating around the sibling.

Example command:

```text
echo 29 10 20 5 7 12 17 25 30 22 27 35 40 37 32 28 24 21 18 16 14 13 11 9 8 6 4 3 2 1 | ./program053
```

## AVL trees

An AVL tree is a BST that stores a height at every node and keeps the two child heights within 1 of each other. The balance factor of a node is

```text
bf(x) = height(x.left) - height(x.right)
```

Every node must have `bf` equal to `-1`, `0`, or `1`. A leaf has height `1`. The shared `nil` sentinel has height `0`. That bound keeps the tree height `O(lg n)`, so search, insert, and delete stay logarithmic even if the keys arrive sorted.

```mermaid
flowchart TD
    N20["20 h=3 bf=0"] --> N10["10 h=2 bf=0"]
    N20 --> N30["30 h=1 bf=0"]
    N10 --> N5["5 h=1"]
    N10 --> N15["15 h=1"]
```

Program: [program054.cpp](program054.cpp)

```cpp
void update_height(Node *x) {
    x->height = 1 + std::max(x->left->height, x->right->height);
}
```

A red-black tree allows a longer path on one side, up to twice the black height. An AVL tree is stricter: the two sides of every node differ by at most one level. AVL search is therefore a little tighter, and insert or delete may rotate more often.

### The four imbalance cases

Insert first hangs the new node as a BST leaf, then walks back toward the root. At each ancestor it recomputes the height and, if `|bf| = 2`, rotates.

```cpp
void avl_insert_fixup(AVLTree &tree, Node *z) {
    while(z != tree.nil) {
        update_height(z);
        avl_balance(tree, z);
        z = z->parent;
    }
}
```

`avl_balance` looks at the taller side and at which grandchild is taller.

**Left-left.** The left child is at least as tall on its own left. One right rotation fixes it.

```mermaid
flowchart TD
    subgraph beforeLL["insert 10 under 30, 20"]
        A30["30 bf=2"] --> A20["20"]
        A20 --> A10["10"]
    end
    subgraph afterLL["right-rotate 30"]
        B20["20"] --> B10["10"]
        B20 --> B30["30"]
    end
```

**Right-right.** The mirror case. One left rotation fixes it.

```mermaid
flowchart TD
    subgraph beforeRR["insert 30 under 10, 20"]
        C10["10 bf=-2"] --> C20["20"]
        C20 --> C30["30"]
    end
    subgraph afterRR["left-rotate 10"]
        D20["20"] --> D10["10"]
        D20 --> D30["30"]
    end
```

**Left-right.** The left child is taller on the right. A single right rotation would leave the tree unbalanced. First left-rotate the left child, then right-rotate the unbalanced node.

```mermaid
flowchart TD
    subgraph beforeLR["insert 20 under 30, 10"]
        E30["30 bf=2"] --> E10["10"]
        E10 --> E20["20"]
    end
    subgraph afterLR["left-rotate 10, then right-rotate 30"]
        F20["20"] --> F10["10"]
        F20 --> F30["30"]
    end
```

**Right-left.** The mirror case: right-rotate the right child, then left-rotate the unbalanced node.

```cpp
void avl_balance(AVLTree &tree, Node *z) {
    int bf = z->left->height - z->right->height;
    if (bf == 2) {
        if (z->left->left->height >= z->left->right->height) {
            right_rotate(tree, z);
        } else {
            left_rotate(tree, z->left);
            right_rotate(tree, z);
        }
    } else if (bf == -2) {
        if (z->right->right->height >= z->right->left->height) {
            left_rotate(tree, z);
        } else {
            right_rotate(tree, z->right);
            left_rotate(tree, z);
        }
    }
}
```

Each rotation updates the heights of the two nodes that moved. The same rotations as in the red-black tree preserve BST order; AVL uses them to restore heights rather than colors.

Example: insert `30, 20, 10`. After `10` arrives, `30` has balance factor `2` and the left-left case applies. The right rotation makes `20` the root, with children `10` and `30`.

Insert `30, 10, 20`. After `20` arrives, `30` has balance factor `2`, but the new key sits on the right of `10`. The left-right case applies: left-rotate `10`, then right-rotate `30`. The root is again `20`.

### Delete

Delete is the BST delete. A node with two children is replaced by its successor, the minimum of the right subtree. After the structural change, fixup starts at the parent of the node that actually moved or disappeared and walks to the root, updating heights and rebalancing. Unlike insert, one rotation may not be enough: a rotation can shorten a subtree and expose another imbalance higher up, so the walk continues.

```cpp
avl_delete_fixup(tree, p);
```

### Example from the program

```text
echo 29 10 20 5 7 12 17 25 30 22 27 35 40 37 32 28 24 21 18 16 14 13 11 9 8 6 4 3 2 1 | ./program054
```

The keys are inserted in the order `10, 20, 5, …, 1`. A plain BST would grow long left and right spines. The AVL tree rebalances as it goes. After all 29 inserts the root is `20` and the height is `6`:

```text
                         20
            10                       30
        7        14              25        37
      3   9    12  17          22  27    35  40
     2 5 8    11 13 16 18    21 24    28 32
    1  4 6
```

Every printed node shows `key(height)`. The root prints `20(6)`.

Delete then removes `10`. `10` has two children, so its successor `11` moves into that place. The printed root stays `20(6)`, and the left child of `20` becomes `11`.

### Related augmented trees

[program055.cpp](program055.cpp) augments a red-black tree with subtree `size`. The `i`-th smallest key is found by comparing `i` with `left.size + 1`:

```cpp
int r = x->left->size + 1;
if (i == r) {
    return x;
} else if (i < r) {
    x = x->left;
} else {
    i = i - r;
    x = x->right;
}
```

[program056.cpp](program056.cpp) stores intervals and a subtree `max` endpoint. Search goes left when the left subtree can still overlap the query:

```cpp
if (x->left != tree.nil && x->left->max >= low) {
    x = x->left;
} else {
    x = x->right;
}
```

## Dynamic programming

Dynamic programming applies when a problem has optimal substructure and overlapping subproblems. The solution of a large instance is built from solutions of smaller instances, and those smaller instances repeat. The algorithm stores each subproblem answer once.

Two fill orders appear in this folder:

- **Memoization**: recurse as usual, but return a stored answer on a cache hit.
- **Tabulation**: fill a table from small subproblems to large ones.

```mermaid
flowchart BT
    R0["r_0 = 0"] --> R1["r_1"]
    R0 --> R2["r_2"]
    R1 --> R2
    R0 --> R3["r_3"]
    R1 --> R3
    R2 --> R3
    R0 --> R4["r_4"]
    R1 --> R4
    R2 --> R4
    R3 --> R4
```

Each later rod length reads earlier lengths. That is the overlapping-subproblem picture.

### Rod cutting

A rod of length `n` can be cut into pieces. Piece length `i` sells for price `p[i]`. Find the maximum revenue.

The recurrence is

```text
r[0] = 0
r[j] = max over i = 1..j of  p[i] + r[j - i]
```

The first piece has length `i`. The remainder `j - i` is the same problem, already solved.

Naive recursion, [program057.cpp](program057.cpp):

```cpp
int cut_rod(int a[50], int n) {
   if (n == 0) {
       return 0;
   }
   int q = INT_MIN;
   for (int i = 1; i <= n; i++) {
       q = max(q, a[i] + cut_rod(a, n - i));
   }
   return q;
}
```

This recomputes the same lengths many times. The call count is `2^n`.

Memoized version, [program058.cpp](program058.cpp): if `r[n] >= 0`, return the cache; otherwise compute and store.

```cpp
if (r[n] >= 0) {
    return r[n];
}
```

Bottom-up version, [program059.cpp](program059.cpp):

```cpp
r[0] = 0;
for (int j = 1; j <= n; j++) {
    int q = INT_MIN;
    for (int i = 1; i <= j; i++) {
        q = std::max(q, a[i] + r[j - i]);
    }
    r[j] = q;
}
```

The outer index `j` is the rod length being solved now. When the inner loop runs, every `r[j - i]` is already known.

Example prices `1, 5, 8, 9` for lengths `1..4`:

| length `j` | best first cut | `r[j]` |
|------------|----------------|--------|
| 1 | 1 | 1 |
| 2 | 2 | 5 |
| 3 | 3 | 8 |
| 4 | 2 + remainder 2 | 10 |

[program060.cpp](program060.cpp) also stores the chosen first cut and prints the pieces.

### Matrix-chain multiplication

Matrix multiplication is associative, but the parenthesization changes the number of scalar multiplications. `m[i][j]` is the cheapest cost of multiplying `A_i … A_j`. The split after `A_k` costs the left chain, the right chain, and the final multiply:

```text
m[i][i] = 0
m[i][j] = min over k = i..j-1 of  m[i][k] + m[k+1][j] + p[i-1] * p[k] * p[j]
```

```mermaid
flowchart TD
    Full["A_i ... A_j"] --> Left["A_i ... A_k"]
    Full --> Right["A_k+1 ... A_j"]
    Left --> Cost["m_i,k + m_k+1,j + p_i-1 * p_k * p_j"]
    Right --> Cost
```

Programs: [program063.cpp](program063.cpp) fills `m` and the split table `s`. [program064.cpp](program064.cpp) prints the parenthesization. [program065.cpp](program065.cpp) is the exponential recursion. [program066.cpp](program066.cpp) memoizes that recursion. [program061.cpp](program061.cpp) and [program062.cpp](program062.cpp) multiply a concrete chain.

```cpp
for (int l = 2; l <= n; l++) {
    for (int i = 1; i <= n - l + 1; i++) {
        int j = i + l - 1;
        m[i][j] = INT_MAX;
        for (int k = i; k <= j - 1; k++) {
            int q = m[i][k] + m[k + 1][j] + p[i - 1] * p[k] * p[j];
            if (q < m[i][j]) {
                m[i][j] = q;
                s[i][j] = k;
            }
        }
    }
}
```

`l` is the chain length. Shorter chains are finished before a longer chain asks for them.

For dimensions `30 35 15 5 10 20 25`, the cheapest product costs `15125` and parenthesizes as `((A1(A2A3))((A4A5)A6))`.

### Longest common subsequence

`dp[i][j]` is the LCS length of the first `i` characters of `X` and the first `j` characters of `Y`.

```text
if X[i] == Y[j]:
    dp[i][j] = dp[i-1][j-1] + 1
else:
    dp[i][j] = max(dp[i-1][j], dp[i][j-1])
```

Program: [program067.cpp](program067.cpp)

```cpp
if (word1[i - 1] == word2[j - 1]) {
    dp[i][j] = dp[i - 1][j - 1] + 1;
} else {
    dp[i][j] = std::max(dp[i - 1][j], dp[i][j - 1]);
}
```

The matching case consumes both characters. The mismatch case drops one character from the side that leaves the longer subsequence. `print_solution` walks the table backward and emits the matched characters.

### Optimal binary search tree

Keys `k1 < … < kn` are searched with probabilities `p[i]`. Dummy keys `d_i` cover unsuccessful searches. `e[i][j]` is the expected search cost of an optimal tree for keys `k_i … k_j`. Trying each key `k_r` as the root gives

```text
w[i][j] = w[i][j-1] + p[j] + q[j]
e[i][j] = min over r = i..j of  e[i][r-1] + e[r+1][j] + w[i][j]
```

Program: [program068.cpp](program068.cpp)

```cpp
double t = e[i][r - 1] + e[r + 1][j] + w[i][j];
if (t < e[i][j]) {
    e[i][j] = t;
    root[i][j] = r;
}
```

The extra `w[i][j]` appears because every key in the subtree is one level deeper than in the two child problems.

### Activity selection by dynamic programming

Activities are sorted by finish time. `c[i][j]` is the largest compatible set strictly between fictitious activities `i` and `j`. If `a_k` fits in that gap,

```text
c[i][j] = max(c[i][j], c[i][k] + c[k][j] + 1)
```

Program: [program069.cpp](program069.cpp)

```cpp
if (f[i] <= s[k] && f[k] <= s[j] && c[i][k] + c[k][j] + 1 > c[i][j]) {
    c[i][j] = c[i][k] + c[k][j] + 1;
    act[i][j] = k;
}
```

The greedy programs for the same problem are [program070.cpp](program070.cpp) and [program071.cpp](program071.cpp).

### 0-1 knapsack

Item `i` has weight `w[i]` and value `v[i]`. Each item may be taken once. `dp[i][j]` is the best value using the first `i` items and capacity `j`.

```text
if j < w[i]:
    dp[i][j] = dp[i-1][j]                  skip, it does not fit
else:
    dp[i][j] = max(dp[i-1][j],            skip
                   dp[i-1][j-w[i]] + v[i]) take
```

Program: [program072.cpp](program072.cpp)

```cpp
if (j < w[i]) {
    dp[i][j] = dp[i - 1][j];
} else {
    dp[i][j] = std::max(dp[i - 1][j], dp[i - 1][j - w[i]] + v[i]);
}
```

The take branch reads the previous row, so item `i` is not reused. For weights `10, 20, 30`, values `60, 100, 120`, and capacity `50`, the answer is `220` from items 2 and 3.

The fractional version is greedy: [program073.cpp](program073.cpp).

### Coin changing by dynamic programming

`c[p]` is the fewest coins that sum to `p`. Trying every denomination `d[i] <= p` gives

```text
c[0] = 0
c[p] = min over i with d[i] <= p of  c[p - d[i]] + 1
```

Program: [program075.cpp](program075.cpp)

```cpp
if (d[i] <= p && c[p - d[i]] + 1 < c[p]) {
    c[p] = c[p - d[i]] + 1;
    s[p] = d[i];
}
```

`s[p]` remembers one coin used for amount `p`, so the coin list can be reconstructed. For denominations `1, 3, 4` and amount `6`, dynamic programming uses two coins, `3 + 3`. The greedy choice `4 + 1 + 1` uses three. Greedy coin change is [program076.cpp](program076.cpp).

### Maximum subarray by a linear scan

`dp[i]` is the best subarray that ends at index `i`:

```text
dp[0] = a[0]
dp[i] = max(a[i], dp[i-1] + a[i])
```

Either start a new subarray at `i`, or extend the best subarray that ended at `i - 1`. The answer is the maximum `dp[i]`.

Program: [program012.cpp](program012.cpp)

```cpp
} else if (a[i] > dp[i - 1] + a[i]) {
    trav[i] = i;
    dp[i] = a[i];
} else {
    trav[i] = trav[i - 1];
    dp[i] = dp[i - 1] + a[i];
}
```

## Greedy algorithms

A greedy algorithm makes the locally best choice and never reconsiders it. It is correct when the problem has the greedy-choice property: some optimal solution begins with that local choice, and the remainder is the same problem on a smaller instance.

```mermaid
flowchart LR
    S["remaining problem"] --> C["choose the local best candidate"]
    C --> K{"candidate feasible?"}
    K -->|yes| T["take it"]
    K -->|no| D["discard it"]
    T --> S
    D --> S
```

### Activity selection

Sort activities by finish time. Always take the next activity that starts after the last chosen activity finishes. That choice leaves the largest remaining window.

```mermaid
gantt
    title Activities sorted by finish time
    dateFormat X
    axisFormat %s
    section chosen
    a1 : 0, 4
    a4 : 5, 7
    a8 : 8, 11
    a11: 12, 16
```

Programs: [program070.cpp](program070.cpp) is the recursive selector, [program071.cpp](program071.cpp) is the iterative one.

```cpp
int m = k + 1;
while (m <= n && s[m] < f[k]) {
    m++;
}
if (m <= n) {
    a[m] = 1;
    recursive_activity_selector(s, f, m, n, a);
}
```

`k` is the last selected activity. The scan skips every activity that starts too early, then selects the first compatible one.

CLRS sample, 11 activities:

```text
i:  1  2  3  4  5  6  7  8  9 10 11
s:  1  3  0  5  3  5  6  8  8  2 12
f:  4  5  6  7  9  9 10 11 12 14 16
```

One optimal set is activities `1, 4, 8, 11`.

### Fractional knapsack

Items may be taken in fractions. Sort by value per weight, take whole items while they fit, then take a fraction of the next item.

Program: [program073.cpp](program073.cpp)

```cpp
if (W >= w[i]) {
    max_value += v[i];
    W -= w[i];
} else {
    max_value += ratio[i] * W;
    break;
}
```

This greedy rule fails for 0-1 knapsack, which is why [program072.cpp](program072.cpp) uses dynamic programming.

### Huffman codes

Huffman coding repeatedly merges the two least frequent trees. Rare characters sink deeper and receive longer codes.

```mermaid
flowchart TD
    R100["100"] --> A45["a:45"]
    R100 --> N55["55"]
    N55 --> N25["25"]
    N55 --> N30["30"]
    N25 --> C12["c:12"]
    N25 --> B13["b:13"]
    N30 --> N14["14"]
    N30 --> D16["d:16"]
    N14 --> F5["f:5"]
    N14 --> E9["e:9"]
```

Program: [program074.cpp](program074.cpp)

```cpp
Node *x = extract_min(q, size);
Node *y = extract_min(q, size);
Node *z = createNode(x->frequency + y->frequency, '\0');
z->left = x;
z->right = y;
insert(q, size, z);
```

A left edge is bit `0`, a right edge is bit `1`. The path from the root to a leaf is that character's code.

### Greedy coin change

Give as many of the largest denomination as possible, then continue with the remainder.

Program: [program076.cpp](program076.cpp)

```cpp
count[i] = n / d[i];
n = n % d[i];
total += count[i];
```

For US coins `25, 10, 5, 1` and amount `42`, greedy gives `25 + 10 + 5 + 1 + 1`. For denominations `1, 3, 4` and amount `6`, greedy is not optimal; use [program075.cpp](program075.cpp).

### Greedy choice on a weighted matroid

[program077.cpp](program077.cpp) sorts tasks by decreasing weight and keeps a task when the chosen set stays independent. The sample is the CLRS unit-time task schedule with deadlines and penalties.

## Fibonacci heaps

A Fibonacci heap is a mergeable min-heap: a forest of heap-ordered trees, a circular root list, and a pointer to the smallest root. Insert and union are lazy. They only splice lists. Extract-min does the linking.

A longer diagram walkthrough is in [program081.md](program081.md). Program: [program081.cpp](program081.cpp).

```mermaid
flowchart TD
    subgraph roots["root list"]
        R3["3"]
        R18["18"]
        R7["7"]
    end
    R18 --> C21["21"]
    R18 --> C39["39"]
    C39 --> C52["52"]
    R7 --> C23["23"]
    MIN["H.min"] --> R3
```

Each node stores `key`, `left`, `right`, `parent`, `child`, `degree`, and `mark`. Sibling lists are circular and doubly linked. `degree` is the number of children. `mark` records that a non-root has lost one child since it last became a child.

### Insert and union

Insert hangs a new one-node tree on the root list and updates `min` if needed. After several inserts the heap is only a circular list:

```mermaid
flowchart LR
    N1["1"] --- N52["52"]
    N52 --- N39["39"]
    N39 --- N18["18"]
    N18 --- N1
```

Union concatenates two root lists and keeps the smaller minimum. No trees are linked.

### Extract-min and consolidate

Extract-min removes the minimum root, moves its children onto the root list, and consolidates. Consolidate links roots of equal degree until every remaining root has a distinct degree. The smaller root becomes the parent.

```mermaid
flowchart TD
    subgraph before["two degree-0 roots"]
        A7["7"]
        B23["23"]
    end
    subgraph after["after link"]
        P7["7"] --> Q23["23"]
    end
```

### Decrease-key, cut, and cascading cut

Decrease-key lowers a key. If the node is now smaller than its parent, `cut` moves it to the root list. If the parent is not a root and is unmarked, it is marked. If the parent is already marked, it is cut too, and the same test continues upward.

```mermaid
flowchart TD
    P17["17"] --> P25["25 unmarked"]
    P25 --> C26["26"]
    P25 --> C29["29"]
    P25 --> C27["27"]
```

After `26` is decreased below `25`, `26` becomes a root and `25` is marked. A second lost child cuts `25` as well, because it was already marked.

## Other implemented topics, briefly

These are in the folder and sit in CLRS order around the sections above.

**Elementary sorts and search.** Insertion sort grows a sorted prefix: [program001.cpp](program001.cpp), [program002.cpp](program002.cpp). Linear search scans until the key appears: [program003.cpp](program003.cpp). Bubble sort repeatedly swaps adjacent inversions: [program009.cpp](program009.cpp).

**Order statistics.** Randomized select partitions like quicksort but recurses into only one side: [program035.cpp](program035.cpp), [program036.cpp](program036.cpp).

**Amortized analysis.** Binary counter increment: [program078.cpp](program078.cpp). Dynamic table expansion: [program079.cpp](program079.cpp). Multipop on a stack: [program037_multi_pop.cpp](program037_multi_pop.cpp).

**B-trees.** A node stores several keys and one more child than keys. Search scans the node's keys, then descends into one child: [program080.cpp](program080.cpp).

```cpp
while (i < x->n && k > x->keys[i]) {
    i++;
}
if (i < x->n && k == x->keys[i]) {
    return {x, i};
}
if (x->is_leaf) {
    return {NULL, -1};
}
return b_tree_search(x->children[i], k);
```

## How the later structures reuse earlier ones

```mermaid
flowchart TD
    Rec["recursion"] --> DC["divide and conquer"]
    Rec --> DP["dynamic programming"]
    Heap["binary heap"] --> HS["heapsort and priority queues"]
    HS --> Huf["Huffman coding"]
    Rec --> QS["quicksort partition"]
    QS --> Sel["randomized select"]
    Stack["stack, queue, linked list"] --> Hash["hash table buckets"]
    Hash --> Probe["open addressing probes"]
    BST["binary search tree"] --> RB["red-black tree"]
    RB --> OS["order-statistic tree"]
    RB --> IT["interval tree"]
    BST --> AVL["AVL tree"]
    DP --> GreedyCompare["compare with greedy coin change and activity selection"]
    Heap --> Fib["Fibonacci heap"]
```

A binary heap is a tree stored in an array. A red-black tree is a BST plus colors and rotations. An order-statistic tree or interval tree is a red-black tree plus one extra field. Huffman coding is a greedy loop around a min-heap. Fibonacci heaps keep heap order, but they replace the array layout with a forest of circular lists.
