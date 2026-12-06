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

// Sibling lists are circular. Break the cycle, then delete each node once.
// Each node's destructor frees its own child list.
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

