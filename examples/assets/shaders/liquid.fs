#version 330
// Orthographic sphere tracing of a deforming ring and orbiting droplets.
// The studio lights are analytic, so this needs no textures or environment map.
uniform vec4 params; // seconds, yaw, pitch, material
out vec4 color;

mat2 turn(float a) {
    return mat2(cos(a), -sin(a), sin(a), cos(a));
}

float melt(float a, float b, float k) {
    float q = max(k - abs(a - b), 0.0);
    return min(a, b) - q*q*(0.25/k);
}

float field(vec3 p) {
    float t = params.x;
    vec3 q = p;
    q.xy = turn(0.30*t - 0.28)*q.xy;
    q.xz = turn(0.43 + 0.45*sin(0.78*t) + params.y)*q.xz;
    q.yz = turn(0.47*cos(0.8*t) + params.z)*q.yz;
    // Warp the ring in and out of the picture plane.
    q.z += 0.37*(q.x*q.x - q.y*q.y) + 0.14*sin(q.y*4.4 + t*1.5);
    float r = length(q.xy) - 0.83;
    float d = length(vec2(r, q.z)) - 0.33;
    d += 0.071*sin(4.0*q.x + 1.4*t)*cos(3.2*q.y - t) + 0.065*q.y;
    d = melt(d, length(q - vec3(0.58, 0.58, 0.14)) - 0.45, 0.32);
    d = melt(d, length(q - vec3(-0.75, -0.3, -0.05)) - 0.38, 0.28);
    // Evaluate the loose drops in view space so they remain in frame.
    d = melt(d, length(p - vec3(0.66*sin(t), 0.24*cos(t), 0.36)) - 0.24, 0.19);
    d = melt(d, length(p - vec3(1.16+0.22*sin(1.6*t), 0.68*cos(t), 0.15)) - 0.19, 0.20);
    d = melt(d, length(p - vec3(-1.3+0.23*sin(t), -0.61*cos(t), 0.15)) - 0.14, 0.20);
    d = min(d, length(p - vec3(1.5+0.07*cos(t), 0.82*sin(t - 0.8), -0.24)) - 0.069);
    d = min(d, length(p - vec3(-1.51+0.08*sin(t), 0.8*cos(t+1.3), 0.33)) - 0.055);
    return d;
}

vec3 normalAt(vec3 p) {
    const vec2 e = vec2(0.002, -0.002);
    return normalize(e.xyy*field(p+e.xyy) + e.yyx*field(p+e.yyx)
                   + e.yxy*field(p+e.yxy) + e.xxx*field(p+e.xxx));
}

vec3 studio(vec3 p) {
    vec3 n = normalAt(p);
    vec3 r = reflect(vec3(0, 0, -1), n);
    float edge = pow(1.0-clamp(n.z, 0.0, 1.0), 3.0);
    float occlusion = clamp(0.35 + 0.65*field(p+n*0.21)/0.21, 0.15, 1.0);
    vec3 tint = params.w < 0.5 ? vec3(1.0, 0.016, 0.052)
              : params.w < 1.5 ? vec3(0.85, 0.85, 0.88) : vec3(1.0, 0.22, 0.46);
    float key = max(dot(n, normalize(vec3(-0.5, 0.9, 0.4))), 0.0);
    float band = r.y + r.x*0.36;
    float fill = 0.09 + 0.36*key + 0.44*smoothstep(-0.28, 0.14, band);
    fill += 0.58*exp(-abs(band+0.58)*8.0) + 0.21*sin(r.z*4.6);
    fill += 0.39*pow(abs(r.x), 4.0);
    vec3 col = tint*max(fill, 0.033);
    // Reflections of the overhead softbox, tall strip and rear rim.
    float softbox = dot(r, normalize(vec3(-0.48, 0.79, 0.40)));
    col += vec3(1.0,0.93,0.86)*(0.76*smoothstep(0.915,0.99,softbox) + 0.3*pow(max(0.,softbox), 12.));
    col += vec3(0.9,0.72,0.76)*smoothstep(0.957,0.982, r.x - 0.17*r.y)*smoothstep(-0.4,0.3,r.y);
    col += (tint*0.63+0.16)*smoothstep(0.0,0.035,0.042-abs(band-0.64))*smoothstep(-0.25,0.6,r.z);
    col += (0.32 + tint)*edge;
    return col*occlusion;
}

void main() {
    vec2 uv = (gl_FragCoord.xy - vec2(839.0, 360.0))/187.0;
    vec3 col = vec3(9.0/255.0);
    vec2 cell = mod(gl_FragCoord.xy, 6.0) - 3.0;
    float dots = 1.0-smoothstep(0.65, 1.2, length(cell));
    float radial = 1.0-smoothstep(0.55, 1.88, length(uv));
    col += vec3(0.58,0.07,0.12)*dots*radial;
    if (abs(uv.x) < 1.7) {
        vec3 p = vec3(uv, 1.7);
        for (int i=0; i<100; ++i) {
            float d = field(p);
            if (d < 0.0016) {
                col = studio(p);
                break;
            }
            p.z -= d*0.60;
            if (p.z < -1.6) break;
        }
    }
    float grain = fract(52.982*fract(dot(gl_FragCoord.xy, vec2(0.06711,0.00584))));
    color = vec4(col + (grain - 0.5)*0.041*radial, 1);
}
