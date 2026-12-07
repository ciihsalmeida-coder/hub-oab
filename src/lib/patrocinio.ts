import "server-only";
import { supabaseAdmin } from "@/lib/supabase/admin";

// Representantes do patrocinador que falaram nos painéis: nome, painel, frases, vídeos e fotos (só aprovado).
export async function buscarRepresentantes(slugs: string[]) {
  if (!slugs.length) return [];
  const db = supabaseAdmin();
  const { data: ps } = await db
    .from("palestrantes")
    .select("id, slug, nome, cargo, foto_url, painel_slug")
    .in("slug", slugs);
  const lista = await Promise.all(
    (ps ?? []).map(async (p) => {
      const [painel, falas, fotos, cortes] = await Promise.all([
        db.from("paineis").select("titulo, numero").eq("slug", p.painel_slug).single(),
        db.from("falas").select("id, texto").eq("palestrante_id", p.id).eq("status", "publicado").order("ordem").limit(2),
        db
          .from("fotos")
          .select("id, url, miniatura_url")
          .eq("palestrante_id", p.id)
          .eq("status", "publicado")
          .order("ordem")
          .limit(4),
        db
          .from("cortes")
          .select("id, titulo, video_url, video_web_url, capa_url")
          .eq("palestrante_id", p.id)
          .eq("status", "publicado")
          .not("video_url", "is", null)
          .order("ordem"),
      ]);
      return {
        ...p,
        painel: painel.data,
        falas: falas.data ?? [],
        fotos: fotos.data ?? [],
        cortes: cortes.data ?? [],
      };
    }),
  );
  return slugs.map((s) => lista.find((r) => r.slug === s)).filter((r) => r !== undefined);
}
