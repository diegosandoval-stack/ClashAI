// Tablero espejo: una partida paralela en el simulador de CR-Kata-v2 (MIT / Apache-2.0) que se mantiene al día con lo
// que se ve en pantalla, para darle a su red los datos exactos que la visión no da. Yo soy siempre el lado 0 (abajo).
// Unidades: 1.000 por casilla. Se compila junto al código de CR-Kata; ver construir.sh.
#include "public_search.cpp"

namespace {
struct Espejo : PublicTree {
    int mi_mazo[8]{};
    int faltas_id[MAX_ENTITIES]{}, faltas[MAX_ENTITIES]{}, n_faltas = 0;
    int borradas = 0, movidas = 0, sin_pareja = 0;
    using PublicTree::PublicTree;

    bool inicio(const int* mazo) {
        side = 0;
        n_faltas = borradas = movidas = sin_pareja = 0;
        std::fill_n(known, 8, 0);
        CrSimV2DeckSpec d[2]{};
        for (auto& s : d) s.card_level = s.king_level = 11;
        for (int i = 0; i < 8; ++i) {
            mi_mazo[i] = d[0].card_ids[i] = mazo[i];
            d[1].card_ids[i] = i + 1;                    // relleno: se cambia al ver cada carta
        }
        valid = crsim_v2_battle_init_deck(root.get(), 12345, 1, 2, &d[0], &d[1]) == 0;
        return valid;
    }

    int prometido() { return root->engine->promised_elixir(root->state, 0); }

    // Mi mano (4 cartas, 0 = no se lee), la siguiente y mi elixir entero, como salen en pantalla.
    int mano(const int* cartas, int sigue, int elixir) {
        auto& ms = root->state.match.sides[0];
        const int prom = prometido();
        int libre = ms.elixir - prom;                    // el espejo lleva los decimales; la pantalla, el entero
        if (libre / ELIXIR_SCALE != elixir) {
            libre = libre / ELIXIR_SCALE < elixir ? elixir * ELIXIR_SCALE : (elixir + 1) * ELIXIR_SCALE - 1;
            ms.elixir = std::min(100000, libre + prom);
        }
        if (prom) return 0;                              // con una carta mía en camino, la mano aún va a cambiar
        bool usada[8]{};
        int slots[4];
        auto busca = [&](int base) {
            for (int i = 0; i < 8; ++i)
                if (!usada[i] && mi_mazo[i] == base) { usada[i] = true; return i; }
            return -1;
        };
        for (int i = 0; i < 4; ++i) {
            slots[i] = cartas[i] ? busca(cartas[i]) : -1;
            if (slots[i] < 0) return -1;                 // lectura incompleta: se queda como estaba
        }
        auto& h = ms.hand;
        int cola[8], n = 0;
        if (int k = sigue ? busca(sigue) : -1; k >= 0) cola[n++] = k;
        for (int i = 0; i < h.queue_size; ++i)
            if (unsigned(h.queue[i]) < 8 && !usada[h.queue[i]]) { usada[h.queue[i]] = true; cola[n++] = h.queue[i]; }
        for (int i = 0; i < 8; ++i) if (!usada[i]) cola[n++] = i;
        std::copy_n(slots, 4, h.slots);
        std::copy_n(cola, n, h.queue);
        h.queue_size = n;
        return 0;
    }

    int mia(int hueco, int casilla) { return crsim_v2_battle_submit_action(root.get(), 0, hueco + 1, casilla, nullptr); }

    // Pone la carta ``i`` del bando en (x, y), o en la casilla permitida más cercana: la visión falla por una casilla y una
    // tropa vista tarde puede haber cruzado ya el río. ``alinear`` la lleva luego a donde se ve.
    int poner(int bando, int i, int x, int y) {
        auto& st = root->state;
        auto& ms = st.match.sides[bando];
        const auto& mc = ms.deck[i];
        if (mc.mirror || mc.variant.valid) return -3;
        ms.elixir = std::max(ms.elixir, std::min(100000, int(ct.tables.cards[mc.card_id].mana_cost) * ELIXIR_SCALE));
        uint8_t vale[576]{};
        const int hueco = ms.hand.slot_of(i);
        if (hueco >= 0 && root->engine->legal_tile_mask(st, bando, hueco, vale, false, 11)) {
            const int cx = std::clamp(x / 1000, 0, 17), cy = std::clamp(y / 1000, 0, 31);
            int mejor = 1 << 30, cual = -1;
            for (int k = 0; k < 576; ++k) {
                const int dx = k % 18 - cx, dy = k / 18 - cy, d = dx * dx + dy * dy;
                if (vale[k] && d < mejor) { mejor = d; cual = k; }
            }
            if (cual >= 0 && mejor > 0) { x = cual % 18 * 1000 + 500; y = cual / 18 * 1000 + 500; }
        }
        const int run = st.tick;
        return root->engine->queue_play(st, std::max(0, run - 20), run, bando, mc.card_id, 11, x, y) ? 0 : -4;
    }

    // Una carta que el rival acaba de sacar en (x, y).
    int rival(int base, int x, int y) {
        if (base < 1 || base > 124 || ct.v2_card_to_table_card[base] < 0) return -1;
        const int i = reveal(base, 0);
        return i < 0 ? -2 : poner(1, i, x, y);           // -2: ya se conocen otras 8, una lectura fue mala
    }

    // Una carta mía que se ve en el tablero y el espejo no tiene. El elixir y la mano se corrigen en la mirada siguiente.
    int mia_vista(int base, int x, int y) {
        auto& h = root->state.match.sides[0].hand;
        const int i = int(std::find(mi_mazo, mi_mazo + 8, base) - mi_mazo);
        if (i == 8) return -1;
        if (h.slot_of(i) < 0)
            for (int k = 0; k < h.queue_size; ++k)
                if (h.queue[k] == i) { std::swap(h.slots[0], h.queue[k]); break; }
        return poner(0, i, x, y);
    }

    int& cuenta(int id, bool crear) {
        static int nada;
        for (int i = 0; i < n_faltas; ++i) if (faltas_id[i] == id) return faltas[i];
        nada = 0;
        if (!crear || n_faltas >= MAX_ENTITIES) return nada;
        faltas_id[n_faltas] = id;
        faltas[n_faltas] = 0;
        return faltas[n_faltas++];
    }

    // vistas: n filas [clase, mía, x, y]. clase_de: a qué clase de la visión pertenece cada tropa del simulador (-1 = no se
    // reconoce). Recoloca las que coinciden, borra las que llevan ``paciencia`` miradas sin verse y marca en ``pareja`` las
    // vistas que el espejo no tiene.
    void alinear(int n, const int* vistas, const int* clase_de, int paciencia, int* pareja) {
        auto& st = root->state;
        std::fill_n(pareja, n, 0);
        struct Par { int d, e, v; };
        std::vector<Par> pares;
        std::vector<int> ranuras;
        for (int i = 0; i < st.holder.live_count; ++i) {
            const auto& er = st.holder.live[i];
            if (er.kind != KIND_CHARACTER) continue;
            const auto& c = st.characters[er.slot];
            if (!c.alive || c.is_tower || clase_de[c.unit_id] < 0) continue;
            const bool saliendo = c.state == GridEntityState::DEPLOYING ||
                                  c.state == GridEntityState::WAITING_TO_DEPLOY || c.deploy_countdown > 0;
            const int e = int(ranuras.size());
            ranuras.push_back(i);
            for (int v = 0; v < n; ++v) {
                const int* f = vistas + 4 * v;
                if (f[0] != clase_de[c.unit_id] || f[1] != int((c.side & 1) == 0)) continue;
                const int dx = c.x - f[2], dy = c.y - f[3], d = dx * dx + dy * dy;
                if (d < 4500 * 4500 || saliendo) pares.push_back({d, e, v});
            }
        }
        std::sort(pares.begin(), pares.end(), [](const Par& a, const Par& b) {
            return a.d != b.d ? a.d < b.d : a.e != b.e ? a.e < b.e : a.v < b.v; });
        std::vector<char> hecha(ranuras.size(), 0);
        for (const auto& p : pares) {
            if (hecha[p.e] || pareja[p.v]) continue;
            hecha[p.e] = pareja[p.v] = 1;
            const auto& er = st.holder.live[ranuras[p.e]];
            auto& c = st.characters[er.slot];
            cuenta(er.id, false) = 0;
            if (c.building) continue;
            // La visión da la casilla, no el punto: solo se corrige lo que se salga de ella.
            const int* f = vistas + 4 * p.v;
            const int nx = std::clamp(c.x, f[2] - 700, f[2] + 700), ny = std::clamp(c.y, f[3] - 700, f[3] + 700);
            if (nx == c.x && ny == c.y) continue;
            ++movidas;
            c.prev_x = std::clamp(c.prev_x + nx - c.x, 0, ARENA_W);
            c.prev_y = std::clamp(c.prev_y + ny - c.y, 0, ARENA_H);
            c.x = nx;
            c.y = ny;
        }
        for (size_t e = 0; e < ranuras.size(); ++e) {
            if (hecha[e]) continue;
            const auto& er = st.holder.live[ranuras[e]];
            auto& c = st.characters[er.slot];
            if (++cuenta(er.id, true) < paciencia || !c.has_hit_points) continue;
            c.hp.hit_points = 0;
            c.alive = false;
            c.timers.removal_requested = true;
            ++borradas;
        }
        for (int v = 0; v < n; ++v) sin_pareja += !pareja[v];
    }

    // Vida de 0 a 1: mía izquierda, derecha, rey; suya izquierda, derecha, rey. Negativa = no se lee.
    void torres(const float* vida) {
        auto& st = root->state;
        TowerReadout tw{};
        read_detailed_towers(*root->engine, st, tw);
        const TowerSlots t(tw);
        for (int i = 0; i < 6; ++i) {
            const int s = t.slot[i];
            if (s < 0 || vida[i] < 0 || !st.characters[s].alive) continue;
            auto& c = st.characters[s];
            if (vida[i] == 0) {
                c.hp.hit_points = 0;
                c.alive = false;
                c.timers.removal_requested = true;
            } else {
                c.hp.hit_points = std::max(1, int(std::lround(vida[i] * c.hp.maximum)));
            }
        }
    }
};
}  // namespace

extern "C" {
CRSIM_V2_API Espejo* espejo_crear(const CrSimV2Tables* t) { return new Espejo(t); }
CRSIM_V2_API void espejo_libre(Espejo* e) { delete e; }
CRSIM_V2_API int espejo_inicio(Espejo* e, const int* mazo) { return e->inicio(mazo) ? 0 : -1; }
CRSIM_V2_API int espejo_tick(Espejo* e) { return e->root->state.tick; }
CRSIM_V2_API int espejo_acabada(Espejo* e) { return e->root->have_terminal; }
CRSIM_V2_API int espejo_avanza(Espejo* e, int ticks) { return crsim_v2_battle_step(e->root.get(), ticks); }
CRSIM_V2_API int espejo_mano(Espejo* e, const int* c, int sigue, int elixir) { return e->mano(c, sigue, elixir); }
CRSIM_V2_API int espejo_mia(Espejo* e, int hueco, int casilla) { return e->mia(hueco, casilla); }
CRSIM_V2_API int espejo_rival(Espejo* e, int base, int x, int y) { return e->rival(base, x, y); }
CRSIM_V2_API int espejo_mia_vista(Espejo* e, int base, int x, int y) { return e->mia_vista(base, x, y); }
CRSIM_V2_API void espejo_alinear(Espejo* e, int n, const int* v, const int* clase, int paciencia, int* pareja) {
    e->alinear(n, v, clase, paciencia, pareja);
}
CRSIM_V2_API void espejo_torres(Espejo* e, const float* vida) { e->torres(vida); }
CRSIM_V2_API int espejo_ver(Espejo* e, uint32_t* palabras, uint32_t* efectos) {
    return e->pack(*e->root, 0, palabras, efectos);
}
CRSIM_V2_API void espejo_cuentas(Espejo* e, int* s) {
    s[0] = e->borradas; s[1] = e->movidas; s[2] = e->sin_pareja;
}
CRSIM_V2_API int espejo_tropas(const CrSimV2Tables* t) { return int(t->tables.units.size()); }
CRSIM_V2_API int espejo_nombre(const CrSimV2Tables* t, int i, char* s, int n) {
    const auto v = t->tables.str(t->tables.units[size_t(i)].name);
    const int k = std::min(n - 1, int(v.size()));
    std::memcpy(s, v.data(), size_t(k));
    s[k] = 0;
    return k;
}
// Tropas vivas del espejo: [tropa, mía, x, y, vida]. Para las pruebas.
CRSIM_V2_API int espejo_lista(Espejo* e, int* s, int cabe) {
    auto& st = e->root->state;
    int n = 0;
    for (int i = 0; i < st.holder.live_count && n < cabe; ++i) {
        const auto& er = st.holder.live[i];
        if (er.kind != KIND_CHARACTER) continue;
        const auto& c = st.characters[er.slot];
        if (!c.alive || c.is_tower) continue;
        int* f = s + 5 * n++;
        f[0] = c.unit_id; f[1] = (c.side & 1) == 0; f[2] = c.x; f[3] = c.y; f[4] = c.hp.hit_points;
    }
    return n;
}
}
