/*
   exercise: 081
   page: 505
   description: mergeable heaps
   command: ./program081
*/

#include <iostream>
#include <chrono>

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

