import Anthropic from "@anthropic-ai/sdk";
import { NextResponse, type NextRequest } from "next/server";
import { autorizado } from "@/lib/autorizacao";

export const maxDuration = 120;
export const dynamic = "force-dynamic";

// Kit dos patrocinadores: o robô manda uma foto do evento e uma folha de referência com os logos
// (cada um com o nome embaixo). A IA devolve quais marcas aparecem na foto, onde e com que destaque.
const esquema = {
  type: "object",
  additionalProperties: false,
  required: ["marcas", "cena"],
  properties: {
    cena: {
      type: "string",
      description: "Uma frase curta descrevendo a foto (ex.: palestrante no púlpito; estande da empresa; plateia).",
    },
    marcas: {
      type: "array",
      items: {
        type: "object",
        additionalProperties: false,
        required: ["marca", "onde", "destaque"],
        properties: {
          marca: { type: "string", description: "Nome exatamente como está na folha de referência." },
          onde: {
            type: "string",
            enum: ["painel do palco", "telão", "backdrop", "banner", "estande", "material", "roupa ou crachá", "outro"],
          },
          destaque: {
            type: "string",
            enum: ["grande", "médio", "pequeno"],
            description: "grande: logo legível e de destaque; médio: legível mas secundário; pequeno: dá para reconhecer, mas pequeno ou parcial.",
          },
        },
      },
    },
  },
};

export async function POST(request: NextRequest) {
  if (!(await autorizado(request))) return NextResponse.json({ erro: "Sem permissão." }, { status: 401 });
  const { imagem, referencia, nomes } = (await request.json()) as { imagem: string; referencia: string; nomes: string[] };
  if (!imagem || !referencia || !nomes?.length) return NextResponse.json({ erro: "Faltam dados." }, { status: 400 });

  const anthropic = new Anthropic();
  const resposta = await anthropic.beta.messages
    .stream({
      model: "claude-opus-5-5",
      max_tokens: 3000,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      output_config: { effort: "low", format: { type: "json_schema", schema: esquema } },
      messages: [
        {
          role: "user",
          content: [
            { type: "text", text: "Folha de referência com os logos dos patrocinadores (nome embaixo de cada um):" },
            { type: "image", source: { type: "base64", media_type: "image/jpeg", data: referencia } },
            { type: "text", text: "Foto do evento:" },
            { type: "image", source: { type: "base64", media_type: "image/jpeg", data: imagem } },
            {
              type: "text",
              text: `Quais destes patrocinadores têm o logo visível na foto do evento? Lista: ${nomes.join("; ")}.
Só conte um logo que dá para reconhecer de fato (forma e cores ou nome legível), em qualquer lugar: painel na frente do palco, telão, backdrop, banners, estandes, materiais, roupas.
Não conte o logo da OAB, da ESA, da CAASC nem a identidade visual do congresso. Se nenhum patrocinador aparecer, devolva a lista vazia. Não chute.`,
            },
          ],
        },
      ],
    })
    .finalMessage();
  if (resposta.stop_reason === "refusal") return NextResponse.json({ marcas: [], cena: "" });
  const texto = resposta.content.map((b) => (b.type === "text" ? b.text : "")).join("");
  const r = JSON.parse(texto) as { marcas: { marca: string; onde: string; destaque: string }[]; cena: string };
  const validos = new Set(nomes);
  return NextResponse.json({ cena: r.cena, marcas: r.marcas.filter((m) => validos.has(m.marca)) });
}
