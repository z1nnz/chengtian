// 12/23 草、樹、物件的位置一次放進顯示卡（A1Gpu.cs），這裡依編號取出來。C# 用 Graphics.RenderMeshPrimitives 畫。
#ifndef A1_INST_INCLUDED
#define A1_INST_INCLUDED
#if defined(_A1BUF)
struct A1InstData { float4 r0, r1, r2, tint; };   // 物件→世界的前三列；tint.rgb = 每一個的顏色深淺，tint.w = 鏡像（-1）或正常（1）
StructuredBuffer<A1InstData> _A1Inst; StructuredBuffer<uint> _A1Idx; uint _A1Base;
static A1InstData a1i;
void A1Setup(uint id) { a1i = _A1Inst[_A1Idx[_A1Base + id]]; }
float3 A1ToWorld(float3 p) { float4 q = float4(p, 1); return float3(dot(a1i.r0, q), dot(a1i.r1, q), dot(a1i.r2, q)); }
float3 A1DirToWorld(float3 d) { float3 w = float3(dot(a1i.r0.xyz, d), dot(a1i.r1.xyz, d), dot(a1i.r2.xyz, d)); return w * rsqrt(max(dot(w, w), 1e-12)); }
float3 A1NormalToWorld(float3 n)
{
    float3 w = float3(dot(cross(a1i.r1.xyz, a1i.r2.xyz), n), dot(cross(a1i.r2.xyz, a1i.r0.xyz), n), dot(cross(a1i.r0.xyz, a1i.r1.xyz), n)) * a1i.tint.w;
    return w * rsqrt(max(dot(w, w), 1e-20));
}
#endif
#endif
