#version 330
// One orbit per pixel. Smooth escape time controls the ink bands, while
// the derivative of the orbit gives a distance estimate for the bright rim.
uniform vec4 view;   // complex center, magnification, palette
out vec4 color;

vec3 ink(float t, float map) {
    vec3 shadow = vec3(.034, .025, .03);
    vec3 mid = vec3(.45, .012, .075);
    vec3 bright = vec3(1., .105, .184);
    vec3 light = vec3(1., .93, .85);
    if (map > 1.5) {
        mid = vec3(.24,.22,.21);
        bright = vec3(.73,.7,.69);
    } else if (map > .5) {
        mid = vec3(.26,.06,.24);
        bright = vec3(1.,.27,.53);
        light = vec3(1.,.91,.56);
    }
    vec3 base = mix(shadow,mid,smoothstep(.04,.44,t));
    base = mix(base,bright,smoothstep(.38,.75,t));
    return mix(base, light, smoothstep(.71,1.,t));
}

vec3 sampleSet(vec2 c, float pixels, float map) {
    vec3 inside = vec3(.028,.026,.031);
    float y2 = c.y*c.y;
    float q = (c.x-.25)*(c.x-.25)+y2;
    if (q*(q+c.x-.25)<=.25*y2 || (c.x+1.)*(c.x+1.)+y2<.0625) return inside;
    vec2 z=vec2(0), dz=vec2(0);
    float r2=0.;
    int i=0;
    for (; i<240; ++i) {
        dz=vec2(2.*(z.x*dz.x-z.y*dz.y)+1.,2.*(z.x*dz.y+z.y*dz.x));
        z=vec2(z.x*z.x-z.y*z.y, 2.*z.x*z.y)+c;
        r2=dot(z,z);
        if (r2>256.) break;
    }
    if(i==240) return inside;
    float t=float(i)+1.-log2(0.5*log(r2));
    float dist=0.5*log(r2)*sqrt(r2)/max(length(dz),1.e-6)*pixels;
    float bands=0.5+0.5*cos(0.76*t+1.3);
    float filament=0.5+0.5*cos(3.2*t);
    float light=0.19+0.62*bands+0.17*filament;
    light=mix(0.08,light,1.0-smoothstep(14.,106.,dist));
    light+=0.19*exp(-abs(fract(t)-.5)*15.);
    light+=0.37*exp(-0.2*dist);
    return ink(clamp(light,0.,1.),map);
}

void main() {
    vec2 p = gl_FragCoord.xy;
    bool preview = p.x < 340.;
    float pixels = preview ? 64. : 210.*view.z;
    vec2 center = preview ? vec2(-.65,0) : view.xy;
    vec2 c = center+(p-(preview ? vec2(178.,200.) : vec2(804.,360.)))/pixels;
    // Rotated four-sample grid to reduce shimmer along thin branches.
    vec2 a=vec2(0.375,0.125)/pixels;
    vec2 b=vec2(-a.y,a.x);
    vec3 col=sampleSet(c+a,pixels,view.w)+sampleSet(c-a,pixels,view.w)
            +sampleSet(c+b,pixels,view.w)+sampleSet(c-b,pixels,view.w);
    color=vec4(0.25*col,1.);
}
