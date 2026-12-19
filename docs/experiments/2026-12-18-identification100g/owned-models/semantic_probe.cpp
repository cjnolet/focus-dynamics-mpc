// Owned mathematical probe: no vendor linkage or vendor execution.
#include <math.h>
#include <stdio.h>

static double inverseOutput(double x) {
    if (x < -30.0) return 0.0;
    if (x > 24.0) return 1000.0;
    if (x == -30.0) return 0.0;
    if (x == 0.0) return 500.0;
    if (x == 24.0) return 1000.0;
    if (x < 0.0) return 0.0 + ((x - (-30.0)) * (500.0 - 0.0)) / (0.0 - (-30.0));
    return 500.0 + ((x - 0.0) * (1000.0 - 500.0)) / (24.0 - 0.0);
}

static double interpolatedOutput(double s) {
    s = fmax(0.0, fmin(1000.0, s));
    if (s == 0.0) return -30.0;
    if (s == 500.0) return 0.0;
    if (s == 1000.0) return 24.0;
    if (s < 500.0) return -30.0 + ((s - 0.0) * (0.0 - (-30.0))) / (500.0 - 0.0);
    return 0.0 + ((s - 500.0) * (24.0 - 0.0)) / (1000.0 - 500.0);
}

static double fractionQuantize(double v) {
    double i = floor(v);
    double f = v - i;
    f = (1.0 / 0.1) * f;
    f = floor(f + 0.5);
    return i + 0.1 * f;
}

int main() {
    double x;
    while (scanf("%la", &x) == 1) {
        double s = inverseOutput(x);
        double limited = fmax(0.0, fmin(1000.0, s));
        double v = interpolatedOutput(limited);
        printf("%a %a %a %a\n", s, limited, v, fractionQuantize(v));
    }
}
