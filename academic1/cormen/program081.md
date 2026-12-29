# Fibonacci heaps

A Fibonacci heap is a forest of heap-ordered trees plus a pointer to the smallest root. The trees are lazy: `insert` and `union` only splice lists, and the expensive reshaping waits until `extract-min`.

`program081.cpp` stores that forest with the CLRS fields and operations.

## What a node stores

```text
key     the value used for heap order
left    previous sibling in a circular doubly linked list
right   next sibling in that same list
parent  parent node, or NIL if this node is a root
child   one child; the other children are reached through left/right
degree  number of children
mark    TRUE if this node has lost a child since it last became a child of someone
```

The heap itself stores only:

```text
min   pointer to the root with the smallest key
size  number of nodes, CLRS H.n
```

## Two kinds of circular lists

Every sibling list is circular and doubly linked. The same `left`/`right` pointers are used for two lists:

1. the **root list**, whose members have `parent = NIL`
2. each node's **child list**

A one-node list points at itself:

```text
        +-----+
        |  7  |
        +-----+
         ^   |
         |   v
         +---+
        left/right of 7 are 7
```

A three-node root list:

```text
   min
    |
    v
   [3] <-> [18] <-> [7]
    ^                 |
    +-----------------+
```

Walking `right` from any node eventually returns to that node. `print_heap` uses that walk and prints only roots.

Children use the same shape. If `18` has children `21` and `39`:

```text
        18
       /  \
     21 <-> 39
      ^      |
      +------+
```

`18.child` may point at either child. `18.degree` is 2.

## Heap order

Every child key is at least as large as its parent key. Roots are not ordered against each other, except that `min` names the smallest root.

```text
        7                 18
        |                /  \
       23              21    39
                              |
                             52
```

Here `7 <= 23`, `18 <= 21`, `18 <= 39`, and `39 <= 52`. The heap minimum is `7`, even though `18` is also a root.

## After inserts: a list of one-node trees

`make_fib_heap` creates an empty heap: `min = NIL`, `size = 0`.

`fib_heap_insert` makes the new node a degree-0 unmarked root and splices it into the root list. It does not link trees.

Insert `23, 7, 21, 3, 18, 39, 52, 1`:

```text
min
 |
 v
[1] <-> [52] <-> [39] <-> [18] <-> [21] <-> [23] <-> [7] <-> [3]
 ^                                                                  |
 +------------------------------------------------------------------+
```

Each box is a tree of degree 0. `size = 8`, `min` points at `1`. Finding the minimum is O(1) because the pointer is already stored.

## Union: concatenate two root lists

`fib_heap_union` creates a new heap, concatenates the two root lists, and keeps the smaller of the two minima.

```text
H1:   [4] <-> [15] <-> [10]          min = 4
H2:   [2] <-> [12] <-> [8]           min = 2

union:
      [2] <-> [12] <-> [8] <-> [4] <-> [15] <-> [10]
       ^                                         |
       +-----------------------------------------+
      min = 2, size = 6
```

No tree is linked during union. The two input heaps no longer own the nodes.

## Extract-min

`fib_heap_extract_min` removes the minimum root and then rebuilds a compact forest.

Start from the insert example and extract `1`. `1` has no children, so it is simply removed from the root list:

```text
before:  [1] <-> [52] <-> [39] <-> [18] <-> [21] <-> [23] <-> [7] <-> [3]
after:   [52] <-> [39] <-> [18] <-> [21] <-> [23] <-> [7] <-> [3]
```

Then `consolidate` links trees until every remaining root has a distinct degree.

### Link

`fib_heap_link(H, y, x)` assumes `x.key <= y.key`. It removes `y` from the root list and makes `y` a child of `x`:

```text
before:     x          y
            |          |
           ...        ...

after:      x
           / \
         ...  y
              |
             ...
```

`x.degree` increases by 1, and `y.mark` becomes FALSE.

### Consolidate on this example

All seven remaining roots start with degree 0. Linking equal degrees produces:

```text
        3                 18                 7
                         /  \                |
                       21    39             23
                              |
                             52
```

Root degrees are now `0`, `2`, and `1`. `min` points at `3`.

The next extract removes `3`. `3` still has degree 0, so no children are promoted. Consolidate sees roots `18` and `7`, whose degrees already differ, and leaves them:

```text
        7                 18
        |                /  \
       23              21    39
                              |
                             52
```

`min` is now `7`.

### When the extracted root has children

If the minimum root has children, those children are first moved onto the root list and their `parent` pointers become NIL. Then the old root is removed, and consolidate runs.

```text
extract 7:

        7                 18
        |                /  \
       23              21    39
                              |
                             52

promote 23, remove 7:

       [23] <-> [18]
                 /  \
               21    39
                      |
                     52
```

`23` has degree 0 and `18` has degree 2, so they stay separate roots. `min` becomes `18`.

## Decrease-key, cut, and cascading cut

`fib_heap_decrease_key(H, x, k)` lowers `x.key` to `k`. If `x` is a root, or if the new key is still at least the parent key, the trees stay put. If the new key is smaller than the parent key, heap order is broken and `cut` moves `x` to the root list.

### Cut

`cut(H, x, y)` removes child `x` from parent `y`:

```text
before:        y                 after:     y              x
              / \                          / \             |
            ...  x                       ...  ...        children of x
                 |
              children of x
```

`y.degree` drops by 1. `x` becomes an unmarked root. If `y` is not a root, `cascading_cut` then inspects `y`.

### Marks

A mark records that a non-root has already lost one child:

- first lost child: set `mark = TRUE` and leave the node where it is
- second lost child: cut the marked node too, then inspect its parent

Roots are never marked. A node also becomes unmarked when it is linked under a new parent.

### Example from the demo

Insert `16, 5, 14, 9, 11, 3, 7, 12` and extract `3`. Consolidate leaves:

```text
        5           7                 14
                   / \                |
                 12   9              16
                      |
                     11
```

Decrease `16` to `1`. `1 < 14`, so `16` is cut. `14` is a root, so cascading cut stops. The node that used to be `16` is now a root with key `1`:

```text
        1           7                 14              5
                   / \
                 12   9
                      |
                     11
```

`min` moves to `1`.

### Cascading cut

A deeper tree is needed to see a cascade. Suppose this fragment is already in the heap, and `25` is unmarked:

```text
           17
            |
           25
         /  |  \
       26  29   27
           / \    \
         30  31    28
              |
             32
```

Decrease `26` to `24`. Cut `26`; `25` loses its first child and is marked:

```text
           17                 24
            |
           25*          * means marked
           /  \
         29    27
```

Decrease `29` to `23`. Cut `29`. `25` is already marked, so `25` is cut as well. `17` is a root, so the cascade stops and `17` is not marked:

```text
           17         25         23         24
          /  \         |        /  \
        ...  ...      27      30    31
                       |             |
                      28            32
```

The marked node `25` is now an unmarked root. One decrease-key can therefore move a whole chain of marked ancestors onto the root list.

## How the operations change the forest

| operation | trees | root list | min |
|-----------|--------|-----------|-----|
| `insert` | adds a one-node tree | splices that node in | updated if the new key is smaller |
| `union` | keeps every tree | concatenates the two lists | smaller of the two minima |
| `extract-min` | promotes the min root's children, then links equal degrees | rebuilt by consolidate | smallest remaining root |
| `decrease-key` | may cut a node, then marked ancestors | cut nodes become new roots | updated if the decreased key is smaller |

Insert, union, and decrease-key leave the forest loose on purpose. Extract-min is the operation that restores the distinct-degree shape.
