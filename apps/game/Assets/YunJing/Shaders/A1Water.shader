// A1 青溪村的溪水（核心組 12/19）。Blender 匯出的溪面網格沒有固定的 UV 排法，所以全部用世界座標：
//   - 兩層漣漪往下游漂（村裡的溪大致往 -Z 流），擾動法線；
//   - 淺綠到深青的顏色，用一層慢慢變化的雜訊讓溪面有深淺；
//   - 斜看時反射天空（Fresnel）、太陽亮點；
//   - Unity 霧，遠處溪水跟地面一起淡掉（Blender 那邊溪水也套了遠處霧氣）。
Shader "YunJing/A1Water"
{
    Properties
    {
        _Shallow ("Shallow colour", Color) = (0.30, 0.50, 0.44, 1)
        _Deep ("Deep colour", Color) = (0.10, 0.27, 0.27, 1)
        _Sky ("Sky reflection", Color) = (0.70, 0.80, 0.88, 1)
        _Flow ("Flow direction (xz)", Vector) = (0, 0, -1, 0)
        _Speed ("Flow speed (m/s)", Float) = 0.5
        _Ripple ("Ripple strength", Range(0, 1)) = 0.3
        _Gloss ("Sun glint sharpness", Range(16, 512)) = 180
        _Alpha ("Opacity", Range(0, 1)) = 0.82
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Water"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Shallow, _Deep, _Sky; float4 _Flow;
                float _Speed, _Ripple, _Gloss, _Alpha;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float fogCoord : TEXCOORD1; };

            Varyings vert(Attributes v)
            {
                Varyings o; VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = p.positionCS; o.positionWS = p.positionWS; o.fogCoord = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            float hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float noise(float2 p)
            {
                float2 i = floor(p), f = frac(p); float2 u = f * f * (3 - 2 * f);
                return lerp(lerp(hash(i), hash(i + float2(1, 0)), u.x), lerp(hash(i + float2(0, 1)), hash(i + float2(1, 1)), u.x), u.y);
            }
            float ripples(float2 m, float2 fl)
            {
                float t = _Time.y * _Speed;
                return noise(m * 0.9 - fl * t * 1.2) * 0.65 + noise(m * 2.7 + float2(t * 0.15, 0) - fl * t * 2.1) * 0.35;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float2 fl = normalize(_Flow.xz + 1e-4);
                float2 m = i.positionWS.xz; const float e = 0.08;
                float h = ripples(m, fl);
                float dx = (ripples(m + float2(e, 0), fl) - h) / e, dz = (ripples(m + float2(0, e), fl) - h) / e;
                float3 n = normalize(float3(-dx * _Ripple, 1, -dz * _Ripple));
                float3 view = normalize(GetWorldSpaceViewDir(i.positionWS));
                float fresnel = pow(1 - saturate(dot(n, view)), 4);
                half3 colour = lerp(_Shallow.rgb, _Deep.rgb, smoothstep(0.25, 0.75, noise(m * 0.12)));
                colour = lerp(colour, _Sky.rgb, saturate(fresnel * 0.5 + 0.05));
                Light sun = GetMainLight();
                float3 hv = normalize(sun.direction + view);
                colour += sun.color * pow(saturate(dot(n, hv)), _Gloss) * 1.4;
                colour *= lerp(0.8, 1, saturate(dot(n, sun.direction)));
                float alpha = saturate(_Alpha + fresnel * 0.15);
                colour = MixFog(colour, i.fogCoord);
                return half4(colour, alpha);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
