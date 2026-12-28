/*
   exercise: 081
   page: 505
   description: mergeable heaps
   command: ./program081
*/

#include <iostream>
#include <chrono>
#include <vector>

#define PRINT_EXECUTION_DURATION 0

struct Node {
    int key;
    Node *left;
    Node *right;
    Node *parent;
    Node *child;
    int degree;
    bool mark;
    Node(int key) : key(key), left(nullptr), right(nullptr), parent(nullptr), child(nullptr), degree(0), mark(false) {}
    ~Node();
};

void destroy_circular_list(Node *start) {
    if (start == nullptr) {
        return;
    }
    if (start->left != nullptr) {
        start->left->right = nullptr;
        start->left = nullptr;
    }
    while (start != nullptr) {
        Node *next = start->right;
        start->left = nullptr;
        start->right = nullptr;
        delete start;
        start = next;
    }
}

Node::~Node() {
    destroy_circular_list(child);
}

struct FibonacciHeap {
    Node *min;
    int size;
    FibonacciHeap() : min(nullptr), size(0) {}
    ~FibonacciHeap() {
        destroy_circular_list(min);
    }
};

void fib_heap_insert(FibonacciHeap *heap, Node *x) {
    x->degree = 0;
    x->parent = nullptr;
    x->child = nullptr;
    x->mark = false;
    if (heap->min == nullptr) {
        x->left = x;
        x->right = x;
        heap->min = x;
    } else {
        x->left = heap->min;
        x->right = heap->min->right;
        heap->min->right->left = x;
        heap->min->right = x;
    }
    if (x->key < heap->min->key) {
        heap->min = x;
    }
    heap->size++;
}

FibonacciHeap *make_fib_heap() {
    FibonacciHeap *H = new FibonacciHeap();
    H->size = 0;
    H->min = nullptr;
    return H;
}

void concatenate_root_lists(FibonacciHeap *H, FibonacciHeap *H2) {
    if (H->min == nullptr) {
        H->min = H2->min;
        return;
    }
    if (H2->min == nullptr) {
        return;
    }
    Node *H_left = H->min->left;
    Node *H2_left = H2->min->left;
    H_left->right = H2->min;
    H2->min->left = H_left;
    H2_left->right = H->min;
    H->min->left = H2_left;
}

FibonacciHeap *fib_heap_union(FibonacciHeap *H1, FibonacciHeap *H2) {
    FibonacciHeap *H = make_fib_heap();
    H->min = H1->min;
    concatenate_root_lists(H, H2);
    if (H1->min == nullptr || (H2->min != nullptr && H2->min->key < H1->min->key)) {
        H->min = H2->min;
    }
    H->size = H1->size + H2->size;
    H1->min = nullptr;
    H1->size = 0;
    H2->min = nullptr;
    H2->size = 0;
    return H;
}

void fib_heap_link(FibonacciHeap *H, Node *y, Node *x) {
    y->left->right = y->right;
    y->right->left = y->left;
    y->parent = x;
    if (x->child == nullptr) {
        x->child = y;
        y->left = y;
        y->right = y;
    } else {
        y->left = x->child;
        y->right = x->child->right;
        x->child->right->left = y;
        x->child->right = y;
    }
    x->degree++;
    y->mark = false;
    if (H->min == y) {
        H->min = x;
    }
}

void consolidate(FibonacciHeap *H) {
    std::vector<Node *> A(H->size + 1, nullptr);
    std::vector<Node *> roots;
    if (H->min != nullptr) {
        Node *w = H->min;
        do {
            roots.push_back(w);
            w = w->right;
        } while (w != H->min);
    }
    for (Node *w : roots) {
        Node *x = w;
        int d = x->degree;
        while (A[d] != nullptr) {
            Node *y = A[d];
            if (x->key > y->key) {
                Node *tmp = x;
                x = y;
                y = tmp;
            }
            fib_heap_link(H, y, x);
            A[d] = nullptr;
            d++;
        }
        A[d] = x;
    }
    H->min = nullptr;
    for (Node *x : A) {
        if (x == nullptr) {
            continue;
        }
        if (H->min == nullptr) {
            x->left = x;
            x->right = x;
            H->min = x;
        } else {
            x->left = H->min;
            x->right = H->min->right;
            H->min->right->left = x;
            H->min->right = x;
            if (x->key < H->min->key) {
                H->min = x;
            }
        }
    }
}

Node *fib_heap_extract_min(FibonacciHeap *H) {
    Node *z = H->min;
    if (z != nullptr) {
        if (z->child != nullptr) {
            Node *x = z->child;
            Node *start = x;
            do {
                Node *next = x->right;
                x->parent = nullptr;
                x->left = H->min;
                x->right = H->min->right;
                H->min->right->left = x;
                H->min->right = x;
                x = next;
            } while (x != start);
            z->child = nullptr;
        }
        if (z == z->right) {
            H->min = nullptr;
        } else {
            z->left->right = z->right;
            z->right->left = z->left;
            H->min = z->right;
            consolidate(H);
        }
        H->size--;
        z->left = nullptr;
        z->right = nullptr;
        z->degree = 0;
    }
    return z;
}

void cut(FibonacciHeap *H, Node *x, Node *y) {
    if (x->right == x) {
        y->child = nullptr;
    } else {
        x->left->right = x->right;
        x->right->left = x->left;
        if (y->child == x) {
            y->child = x->right;
        }
    }
    y->degree--;
    x->left = H->min;
    x->right = H->min->right;
    H->min->right->left = x;
    H->min->right = x;
    x->parent = nullptr;
    x->mark = false;
}

void cascading_cut(FibonacciHeap *H, Node *y) {
    Node *z = y->parent;
    if (z != nullptr) {
        if (y->mark == false) {
            y->mark = true;
        } else {
            cut(H, y, z);
            cascading_cut(H, z);
        }
    }
}

void fib_heap_decrease_key(FibonacciHeap *H, Node *x, int k) {
    if (k > x->key) {
        return;
    }
    x->key = k;
    Node *y = x->parent;
    if (y != nullptr && x->key < y->key) {
        cut(H, x, y);
        cascading_cut(H, y);
    }
    if (x->key < H->min->key) {
        H->min = x;
    }
}

int main(int argc, char *argv[]) {
    auto start = std::chrono::high_resolution_clock::now();

    //... start code here



    //... end code here

    auto end = std::chrono::high_resolution_clock::now();
    auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end - start);

    if (PRINT_EXECUTION_DURATION) {
        std::cout << "Execution time: " << duration.count() << " ms\n";
    }
    return 0;
}

