// The Roche calculations follow PHOEBE 2.5.4 libphoebe.cpp and constraints/builtin.py.
#include <cmath>
#include <complex>
#include <cstdlib>
#include <cstring>
#include <iomanip>
// The portable build routes upstream console diagnostics away from WASI streams.
struct DiagnosticSink {
    template<class T> const DiagnosticSink& operator<<(const T&) const { return *this; }
    const DiagnosticSink& operator<<(std::ostream&(*)(std::ostream&)) const { return *this; }
    void precision(int) const {}
};
static constexpr DiagnosticSink preview_diagnostic{};
#include "gen_roche.h"
#include "contact.h"

extern "C" double critical_radius(double q, double eccentricity) {
    double potential, result[3];
    if (!gen_roche::critical_area_volume(2, q, 1., 1.-eccentricity, potential, result)) return NAN;
    return std::cbrt(3. * result[1] / (4. * utils::m_pi));
}

// Same directed volume integrals, Richardson extrapolation and precision as the native wrapper.
static double contact_radius(double (&range)[2], int direction, double potential, double q) {
    int steps = 64;
    for (int pass = 0; pass < 2; ++pass) {
        double coarse[3], fine[3];
        gen_roche::area_volume_directed_integration(coarse, 2, direction, range, potential, q, 1., 1., steps, false);
        gen_roche::area_volume_directed_integration(fine, 2, direction, range, potential, q, 1., 1., 2*steps, false);
        const double volume = (16*fine[1] - coarse[1])/15;
        if (!(volume > 0) || !std::isfinite(volume)) return NAN;
        const double error = std::max(std::abs(coarse[1]/volume-1), 16*std::abs(fine[1]/volume-1));
        if (pass == 0 && error > 1e-12) {
            const int needed = int(1.1*steps*std::pow(error/1e-12, .25));
            if (needed > steps) { steps = needed; continue; }
        }
        return std::cbrt(3. * volume / (4. * utils::m_pi));
    }
    return NAN;
}

extern "C" int contact_shape(double q, double fillout, double* result) {
    double critical[3], points[3], neck[2], bounds[2];
    gen_roche::critical_potential(critical, points, 7, q, 1., 1.);
    const double potential = critical[0] + fillout*(std::max(critical[1],critical[2])-critical[0]);
    if (!contact::neck_min(neck, std::cos(utils::m_pi2), q, 1., potential) ||
        !gen_roche::lobe_xrange(bounds, 2, potential, q, 1., 1., true) ||
        neck[0] < bounds[0] || neck[0] > bounds[1]) return 0;
    double primary[2] = {bounds[0], neck[0]}, secondary[2] = {neck[0], bounds[1]};
    result[0] = contact_radius(primary, 1, potential, q);
    result[1] = contact_radius(secondary, -1, potential, q);
    result[2] = potential;
    return std::isfinite(result[0]) && std::isfinite(result[1]);
}

// Row-major affine transform. Vectorize across independent outputs to preserve the inner sum order.
extern "C" void linear(const float* input, const float* weights, const float* bias, float* __restrict output,
                       int rows, int inputs, int outputs) {
    for (int r=0; r<rows; ++r) {
        float* out = output + r*outputs;
        std::memset(out, 0, outputs*sizeof(float));
        for (int i=0; i<inputs; ++i) {
            const float value = input[r*inputs+i];
            const float* w = weights+i*outputs;
            for (int j=0; j<outputs; ++j) out[j] += value*w[j];
        }
        if (bias) for (int j=0; j<outputs; ++j) out[j] += bias[j];
    }
}

// Three-tap circular convolution input, with optional fixed sine/cosine phase channels.
extern "C" void neighbors(const float* input, const float* phase, float* out, int rows, int channels) {
    for (int r=0; r<rows; ++r) {
        for (int offset=-1; offset<=1; ++offset) {
            const int j=(r+offset+rows)%rows;
            std::memcpy(out,input+j*channels,channels*sizeof(float));
            out+=channels;
            if (phase) { *out++=phase[2*j]; *out++=phase[2*j+1]; }
        }
    }
}

extern "C" void upsample(const float* input, float* out, int rows, int channels) {
    for (int r=0; r<rows; ++r) {
        const float* x=input+r*channels;
        const float* next=input+((r+1)%rows)*channels;
        std::memcpy(out,x,channels*sizeof(float));
        out+=channels;
        for (int c=0;c<channels;++c) out[c]=.5f*(x[c]+next[c]);
        out+=channels;
    }
}
