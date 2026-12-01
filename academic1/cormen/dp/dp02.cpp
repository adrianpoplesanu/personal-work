/*
   exercise: 821
   page: https://info.mcip.ro/?cap=Programare%20dinamica
   description: dp
   command: echo 4 4 1 4 2 3 2 9 8 7 3 6 3 8 1 2 3 3 | ./dp/dp02 
*/

#include <iostream>
#include <chrono>

#define PRINT_EXECUTION_DURATION 0

int main(int argc, char *argv[]) {
    auto start = std::chrono::high_resolution_clock::now();

    //... start code here

    int n, m;
    std::cin >> n >> m;
    int a[n][m];
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < m; j++) {
            std::cin >> a[i][j];
        }
    }

    int dp[n][m];
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < m; j++) {
            dp[i][j] = 0;
        }
    }

    for (int j = 0; j < m; j++) {
        for (int i = 0; i < n; i++) {
            if (i == 0) {
                dp[i][j] = 1;
            } else {
                dp[i][j] = 1;
                for (int k = 0; k < i; k++) {
                    if (a[k][j] < a[i][j] && dp[k][j] + 1 > dp[i][j]) {
                        dp[i][j] = dp[k][j] + 1;
                    }
                }
            }
        }
    }

    for (int j = 0; j < m; j++) {
        int max = dp[0][j];
        for (int i = 1; i < n; i++) {
            if (dp[i][j] > max) {
                max = dp[i][j];
            }
        }
        std::cout << max << " ";
    }
    std::cout << "\n";

    //... end code here

    auto end = std::chrono::high_resolution_clock::now();
    auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end - start);

    if (PRINT_EXECUTION_DURATION) {
        std::cout << "Execution time: " << duration.count() << " ms\n";
    }
    return 0;
}

