// Tablero espejo: una partida paralela en el simulador de CR-Kata-v2 (MIT / Apache-2.0) que se mantiene al día con lo
// que se ve en pantalla, para darle a su red los datos exactos que la visión no da. Yo soy siempre el lado 0 (abajo).
// Unidades: 1.000 por casilla. Se compila junto al código de CR-Kata; ver construir.sh.
#include "public_search.cpp"

namespace {
struct Espejo : PublicTree {
    int mi_mazo[8]{};
    bool segura[8]{};                                        // cuáles se han visto ya en mi mano
    int prestada[4]{-1, -1, -1, -1};                         // la carta que había en cada hueco antes de que ``mia_vista`` lo usara
    std::unordered_map<int, int> faltas;                     // miradas seguidas sin ver cada tropa
    // Para saber qué cartas lleva el rival evolucionadas (0) o de héroe (1): cuánto lo hace más probable cada una de las que
    // acompañan (columnas 0-124) y cuánto lo es de partida (125). Nulo: no se supone nada.
    const float* costumbre = nullptr;
    int veces[8]{}, ultima[8]{};                             // cuántas veces ha salido cada carta del rival, y la última
    int borradas = 0, movidas = 0, sin_pareja = 0, salvadas = 0;
    static constexpr int AGUANTE = 1000000;
    int herida_de = -1, herida_id = 0, herida_hasta = 0;     // lo próximo que salga de ese bando sale malherido
    int salto[3]{};                                          // lo de arriba, mientras el espejo está adelantado
    std::unique_ptr<CrSimV2Battle> antes, ahora_mismo;       // cómo estaba en la mirada anterior; y copia mientras se mira adelante
    explicit Espejo(const CrSimV2Tables* t) : PublicTree(t), antes(crsim_v2_battle_create(t)), ahora_mismo(crsim_v2_battle_create(t)) {}

    int ciclo(int bando, int i) { return std::max(1, root->state.match.sides[bando].deck[i].form_row(MatchCard::EVO_FORM).dark_elixir_cost); }

    // Las evoluciones y héroes del rival no se ven escritos: se suponen los más habituales entre las cartas que ha enseñado,
    // sin pasar de los tres huecos que da el juego. Con eso y sus usos se sabe cuándo le toca salir evolucionada.
    void adivina_formas() {
        auto& ms = root->state.match.sides[1];
        int nueva[8]{}, evos = 0, heroes = 0;
        for (int i = 0; i < 8; ++i)
            if (known[i] && ct.tables.cards[ms.deck[i].card_id].champion_unit_id >= 0) ++heroes;
        float prob[8][2]{};
        for (int i = 0; i < 8 && costumbre; ++i) {
            if (!known[i]) continue;
            float z[2];
            for (int f = 0; f < 2; ++f) {
                const float* w = costumbre + (known[i] * 2 + f) * 126;
                z[f] = w[125];
                for (int k = 0; k < 8; ++k) if (known[k]) z[f] += w[known[k]];
            }
            const float suma = 1 + std::exp(z[0]) + std::exp(z[1]);
            for (int f = 0; f < 2; ++f) prob[i][f] = std::exp(z[f]) / suma;
        }
        while (evos + heroes < 3) {
            float mejor = 0.5f;
            int cual = -1, forma = 0;
            for (int i = 0; i < 8; ++i)
                for (int f = 1; known[i] && !nueva[i] && f <= 2; ++f)
                    if ((f == 1 ? evos : heroes) < 2 && prob[i][f - 1] > mejor) {
                        mejor = prob[i][f - 1]; cual = i; forma = f;
                    }
            if (cual < 0) break;
            nueva[cual] = forma;
            ++(forma == 1 ? evos : heroes);
        }
        for (int i = 0; i < 8; ++i) {
            if (!known[i]) continue;
            const int flag = nueva[i] == 1 ? SLOT_FLAG_EVOLUTION : nueva[i] == 2 ? SLOT_FLAG_HERO : 0;
            if (flag == ms.slot_flags[i]) continue;
            ms.slot_flags[i] = flag;
            ms.evolution_counts[i] = nueva[i] == 1 ? veces[i] % (ciclo(1, i) + 1) : 0;
        }
    }

    bool inicio(const int* mazo, const int* formas) {
        side = 0;
        v4_inicio();
        faltas.clear();
        borradas = movidas = sin_pareja = salvadas = 0;
        herida_de = -1;
        std::fill_n(known, 8, 0);
        std::fill_n(veces, 8, 0);
        std::fill_n(segura, 8, false);
        std::fill_n(prestada, 4, -1);
        CrSimV2DeckSpec d[2]{};
        for (auto& s : d) s.card_level = s.king_level = 11;
        for (int i = 0; i < 8; ++i) if (formas && (d[0].slot_flags[i] = formas[i])) d[0].is_modern = 1;
        for (int i = 0; i < 8; ++i) {
            mi_mazo[i] = d[0].card_ids[i] = mazo[i];
            d[1].card_ids[i] = i + 1;                    // relleno: se cambia al ver cada carta
        }
        valid = crsim_v2_battle_init_deck(root.get(), 12345, 1, 2, &d[0], &d[1]) == 0;
        return valid;
    }

    template <class F> void tropas(CrSimV2Battle& b, F&& f) {
        auto& st = b.row.state;
        for (int i = 0; i < st.holder.live_count; ++i) {
            const auto& er = st.holder.live[i];
            if (er.kind != KIND_CHARACTER) continue;
            auto& c = st.characters[er.slot];
            if (c.alive && !c.is_tower) f(er.id, c);
        }
    }

    int paso(int ticks) {
        const int rc = crsim_v2_battle_step(root.get(), ticks);
        if (herida_de < 0 || rc) return rc;
        bool ya = false;
        tropas(*root, [&](int id, CharacterSlot& c) {
            if (id <= herida_id || (c.side & 1) != herida_de || !c.has_hit_points) return;
            c.hp.hit_points = std::max(1, c.hp.maximum * 3 / 10);
            ya = true;
        });
        if (ya || root->state.tick > herida_hasta) herida_de = -1;
        return rc;
    }

    void ranuras_torres(int (&s)[6]) {
        TowerReadout tw{};
        read_detailed_towers(*root->engine, root->state, tw);
        const TowerSlots t(tw);
        std::copy_n(t.slot, 6, s);
    }

    // Una torre solo cae en el espejo si la pantalla lo dice (``vida`` 0). Si no, la partida se daría por acabada antes de
    // tiempo. Mientras se avanza no pueden caer; ``torres`` les pone después la vida que se lee.
    int avanza(int ticks, int n, const int* vistas, const int* clase_de, const float* vida) {
        if (!vida) return avanza(ticks, n, vistas, clase_de);
        int s[6], tenia[6];
        ranuras_torres(s);
        auto& st = root->state;
        for (int i = 0; i < 6; ++i) {
            if (s[i] < 0 || !st.characters[s[i]].alive || vida[i] == 0) { s[i] = -1; continue; }
            auto& hp = st.characters[s[i]].hp;
            tenia[i] = hp.hit_points;
            hp.hit_points += AGUANTE;
        }
        const int rc = avanza(ticks, n, vistas, clase_de);
        for (int i = 0; i < 6; ++i)
            if (s[i] >= 0 && st.characters[s[i]].alive)
                st.characters[s[i]].hp.hit_points = std::clamp(st.characters[s[i]].hp.hit_points - AGUANTE, 1, tenia[i]);
        return rc;
    }

    // Avanza sabiendo lo que se ve al llegar. Si el espejo mata una tropa que en pantalla sigue viva, es que le quedaba más
    // vida: vuelve atrás, se la sube y repite.
    int avanza(int ticks, int n, const int* vistas, const int* clase_de) {
        if (!n) return paso(ticks);
        crsim_v2_battle_clone_active(root.get(), antes.get());
        const int hd = herida_de, hi = herida_id, hh = herida_hasta;
        int rc = paso(ticks);
        int subir[MAX_ENTITIES + 1]{}, ns = 0;
        for (int parte : {25, 60, 100}) {
            if (rc || root->have_terminal) return rc;
            std::vector<char> libre(size_t(n), 1);
            std::vector<int> vivas;
            tropas(*root, [&](int id, CharacterSlot& c) {
                vivas.push_back(id);
                // Cada una se queda con la vista más cercana de su clase.
                int mejor = 4500 * 4500, cual = -1;
                for (int v = 0; v < n; ++v) {
                    const int* f = vistas + 4 * v;
                    if (!libre[size_t(v)] || f[0] != clase_de[c.unit_id] || f[1] != int((c.side & 1) == 0)) continue;
                    const int dx = c.x - f[2], dy = c.y - f[3], d = dx * dx + dy * dy;
                    if (d < mejor) { mejor = d; cual = v; }
                }
                if (cual >= 0) libre[size_t(cual)] = 0;
            });
            const int habia = ns;
            tropas(*antes, [&](int id, CharacterSlot& c) {
                if (c.building || !c.has_hit_points || cuenta(id, false) || std::find(vivas.begin(), vivas.end(), id) != vivas.end())
                    return;
                for (int v = 0; v < n; ++v) {
                    const int* f = vistas + 4 * v;
                    const int dx = c.x - f[2], dy = c.y - f[3];
                    if (!libre[size_t(v)] || f[0] != clase_de[c.unit_id] || f[1] != int((c.side & 1) == 0) ||
                        dx * dx + dy * dy > 3000 * 3000) continue;
                    libre[size_t(v)] = 0;
                    if (std::find(subir, subir + ns, id) == subir + ns && ns < MAX_ENTITIES) subir[ns++] = id;
                    else subir[ns] = -1;                      // ya se le había subido: hace falta más
                    return;
                }
            });
            if (ns == habia && (habia == 0 || subir[ns] != -1)) break;
            subir[ns] = 0;
            crsim_v2_battle_clone_active(antes.get(), root.get());
            herida_de = hd; herida_id = hi; herida_hasta = hh;
            tropas(*root, [&](int id, CharacterSlot& c) {
                if (std::find(subir, subir + ns, id) != subir + ns)
                    c.hp.hit_points = std::max(c.hp.hit_points, c.hp.maximum * parte / 100);
            });
            rc = paso(ticks);
        }
        salvadas += ns;
        return rc;
    }

    int prometido() { return root->engine->promised_elixir(root->state, 0) * ELIXIR_SCALE; }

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
        auto& h = ms.hand;
        bool usada[8]{};
        int slots[4], falta = 0;
        auto busca = [&](int base) {
            for (int i = 0; i < 8; ++i)
                if (!usada[i] && mi_mazo[i] == base) { usada[i] = true; return i; }
            return -1;
        };
        for (int i = 0; i < 4; ++i) slots[i] = cartas[i] ? busca(cartas[i]) : -1;
        const int luego = sigue ? busca(sigue) : -1;
        // Las que no se leen (una nueva tarda más de un segundo): la que ya se creía en ese hueco, si no se está viendo en otro sitio.
        auto toma = [&](int k) { return unsigned(k) < 8 && !usada[k] ? (usada[k] = true, k) : -1; };
        for (int i = 0; i < 4; ++i)
            if (slots[i] < 0) slots[i] = toma(prestada[i] >= 0 ? prestada[i] : h.slots[i]);
        for (int i = 0; i < 4; ++i) {
            if (slots[i] >= 0) continue;
            ++falta;
            const bool vacio = h.slots[i] < 0 && prestada[i] < 0;
            if (vacio && (luego < 0 || (h.queue_size && h.queue[0] == luego))) continue;      // aún la está repartiendo
            for (int k = 0; k < 4 && slots[i] < 0 && !vacio; ++k) slots[i] = toma(prestada[k] >= 0 ? prestada[k] : h.slots[k]);
            for (int k = 0; k < h.queue_size && slots[i] < 0; ++k) slots[i] = toma(h.queue[k]);
        }
        int cola[8], n = 0;
        if (luego >= 0) cola[n++] = luego;
        for (int i = 0; i < h.queue_size; ++i)
            if (const int k = toma(h.queue[i]); k >= 0) cola[n++] = k;
        for (int i = 0; i < 8; ++i) if (!usada[i]) cola[n++] = i;
        std::copy_n(slots, 4, h.slots);
        std::copy_n(cola, n, h.queue);
        h.queue_size = n;
        std::fill_n(prestada, 4, -1);
        return falta ? -1 : 0;
    }

    // Una carta que he tenido en la mano. Si no estaba en mi mazo, ocupa el sitio de una de relleno (las que aún no he visto).
    // ``cierta``: 0 si solo se vio en pequeño, como siguiente; entonces aún se puede cambiar por otra.
    int mi_carta(int base, int cierta) {
        if (base < 1 || base > 124 || ct.v2_card_to_table_card[base] < 0) return -1;
        auto& ms = root->state.match.sides[0];
        int i = int(std::find(mi_mazo, mi_mazo + 8, base) - mi_mazo);
        if (i == 8) {
            i = -1;
            for (int k = 0; k < 8; ++k)
                if (!segura[k] && (i < 0 || (ms.hand.slot_of(i) >= 0 && ms.hand.slot_of(k) < 0))) i = k;
            if (i < 0) return -2;                        // ya se conocen otras 8
            mi_mazo[i] = base;
            ms.deck[i] = root->engine->match_card(ct.v2_card_to_table_card[base]);
            ms.slot_flags[i] = ms.evolution_counts[i] = 0;
        }
        segura[i] |= cierta != 0;
        return 0;
    }

    int mia(int hueco, int casilla) { return crsim_v2_battle_submit_action(root.get(), 0, hueco + 1, casilla, nullptr); }

    // Pone la carta ``i`` del bando en (x, y), o en la casilla permitida más cercana: la visión falla por una casilla y una
    // tropa vista tarde puede haber cruzado ya el río. ``alinear`` la lleva luego a donde se ve.
    // ``forma``: en las cartas con dos formas (Emperatriz Espiritual), lo que cuesta la que se vio.
    int poner(int bando, int i, int x, int y, int herida = 0, int forma = 0) {
        auto& st = root->state;
        auto& ms = st.match.sides[bando];
        const auto& mc = ms.deck[i];
        if (mc.mirror) return -3;
        // La misma tropa que sobrevivió no gasta otro uso de su evolución.
        if (herida && (ms.slot_flags[i] & SLOT_FLAG_EVOLUTION))
            ms.evolution_counts[i] = (ms.evolution_counts[i] + ciclo(bando, i)) % (ciclo(bando, i) + 1);
        int opcion = -1, precio = int(ms.item(i).cost);
        if (mc.variant.valid) {
            for (int k = 0; k < mc.variant.option_count; ++k)
                if (opcion < 0 || int(mc.variant.options[k].cost) == forma) opcion = k;
            precio = int(mc.variant.options[opcion].cost);
        }
        const int coste = std::min(100000, precio * ELIXIR_SCALE);
        ms.elixir = herida ? std::min(100000, ms.elixir + coste) : std::max(ms.elixir, coste);     // la herida ya se pagó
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
        if (herida == 1) {
            herida_de = bando;
            herida_id = 0;
            herida_hasta = run + 3;
            for (int k = 0; k < st.holder.live_count; ++k) herida_id = std::max(herida_id, int(st.holder.live[k].id));
        }
        if (opcion >= 0)
            return root->engine->queue_variant(st, std::max(0, run - 20), run, bando, mc.card_id, opcion, 11, x, y) ? 0 : -4;
        return root->engine->queue_play(st, std::max(0, run - 20), run, bando, mc.card_id, 11, x, y) ? 0 : -4;
    }

    // Una carta que el rival acaba de sacar en (x, y). herida: 1, ya estaba y le queda poca vida; 2, ya estaba y no se sabe.
    int rival(int base, int x, int y, int herida, int forma) {
        if (base < 1 || base > 124 || ct.v2_card_to_table_card[base] < 0) return -1;
        // ``reveal`` da por normal la carta y le borra la cuenta: si le toca salir evolucionada, hay que decírselo.
        int forma_ya = 0;
        for (int k = 0; k < 8; ++k)
            if (known[k] == base && root->state.match.sides[1].is_evolved(k)) forma_ya = CRSIM_V2_FORM_EVO;
        int i = reveal(base, forma_ya);
        if (i < 0) {
            // Ya se conocen otras 8: una lectura fue mala. Sobra la que menos veces ha salido y, si empatan, la más antigua.
            int sobra = 0;
            for (int k = 1; k < 8; ++k)
                if (veces[k] < veces[sobra] || (veces[k] == veces[sobra] && ultima[k] < ultima[sobra])) sobra = k;
            known[sobra] = veces[sobra] = 0;
            i = reveal(base, 0);
            if (i < 0) return -2;
        }
        adivina_formas();
        auto& ms = root->state.match.sides[1];
        if (ms.slot_flags[i] & SLOT_FLAG_HERO) reveal(base, CRSIM_V2_FORM_HERO);
        veces[i] += !herida;
        ultima[i] = root->state.tick;
        if (!herida) {
            const int cual = ms.deck[i].card_id;
            const bool cava = base == 47 || base == 86;
            jugadas.push_back({cual, root->state.tick, x, y, cava ? 5 : 1});
        }
        return poner(1, i, x, y, herida, forma);
    }

    // Una carta que se le apuntó al rival y no era: la tropa se llamaba de otra manera. Recupera su elixir, vuelve a la mano y, si no la había tirado
    // nunca más, deja de contar entre sus ocho. Quita del tablero la tropa de esa clase más cercana a (x, y). Devuelve 1 si la quitó.
    int olvida(int base, int clase, int x, int y, int pagada, const int* clase_de) {
        auto& ms = root->state.match.sides[1];
        for (int i = 0; i < 8; ++i) {
            if (known[i] != base) continue;
            if (pagada) {
                for (size_t k = jugadas.size(); k-- > 0;)
                    if (jugadas[k].carta == ms.deck[i].card_id) { jugadas.erase(jugadas.begin() + long(k)); break; }
                ms.elixir = std::min(100000, ms.elixir + int(ms.item(i).cost) * ELIXIR_SCALE);
                if (veces[i] > 0) --veces[i];
            }
            auto& h = ms.hand;
            if (h.slot_of(i) < 0)
                for (int k = 0; k < h.queue_size; ++k)
                    if (h.queue[k] == i) { std::swap(h.slots[3], h.queue[k]); break; }
            if (!veces[i]) known[i] = 0;
            break;
        }
        CharacterSlot* cual = nullptr;
        long long cerca = 4500LL * 4500;
        tropas(*root, [&](int, CharacterSlot& c) {
            if ((c.side & 1) != 1 || !c.has_hit_points || clase_de[c.unit_id] != clase) return;
            const long long dx = c.x - x, dy = c.y - y;
            if (dx * dx + dy * dy < cerca) { cerca = dx * dx + dy * dy; cual = &c; }
        });
        if (!cual) return 0;
        cual->hp.hit_points = 0;
        cual->alive = false;
        cual->timers.removal_requested = true;
        ++borradas;
        return 1;
    }

    // Una carta mía que se ve en el tablero y el espejo no tiene. El elixir y la mano se corrigen en la mirada siguiente.
    int mia_vista(int base, int x, int y, int herida, int forma) {
        auto& h = root->state.match.sides[0].hand;
        const int i = int(std::find(mi_mazo, mi_mazo + 8, base) - mi_mazo);
        if (i == 8) return -1;
        if (h.slot_of(i) < 0) {
            int hueco = 0;
            while (hueco < 3 && (prestada[hueco] >= 0 || h.slots[hueco] < 0)) ++hueco;
            for (int k = 0; k < h.queue_size; ++k)
                if (h.queue[k] == i) {
                    if (prestada[hueco] < 0) prestada[hueco] = h.slots[hueco];      // ``mano`` la devuelve a su sitio
                    std::swap(h.slots[hueco], h.queue[k]);
                    break;
                }
        }
        return poner(0, i, x, y, herida, forma);
    }

    // Hasta el 30-12-2026 esto era una lista de 192 que no se vaciaba nunca: en una partida movida se llenaba y desde ahí no se borraba ninguna tropa.
    int& cuenta(int id, bool crear) {
        static int nada;
        nada = 0;
        if (crear) return faltas[id];
        const auto it = faltas.find(id);
        return it == faltas.end() ? nada : it->second;
    }

    bool invisible(const CharacterSlot& c) {
        if (c.flags & root->engine->entity_flags().hidden) return true;
        for (int i = 0; i < c.buffs.count; ++i) {
            const auto& b = c.buffs.at(root->state.buff_pool, i);
            if (!b.finished && b.buff_id >= 0 && (ct.buff_status_flags[size_t(b.buff_id)] & BUFF_STAT_INVISIBLE)) return true;
        }
        return false;
    }

    // La Tesla se mete en el suelo cuando no dispara: a 0 está fuera; si no, bajando, abajo o subiendo.
    bool se_esconde(const CharacterSlot& c) { return ct.tables.units[size_t(c.unit_id)].hides_when_not_attacking; }

    // Gólem, Sabueso, Lápida...: dejan tropas al morir. Si ya no se ve y al lado hay crías que el espejo no tiene, allí ya murió.
    bool se_ven_sus_crias(const CharacterSlot& c, int n, const int* vistas, const int* clase_de, int* pareja) {
        const auto& u = ct.tables.units[size_t(c.unit_id)];
        bool hay = false;
        for (const int cria : {u.death_spawn_character_unit_id, u.death_spawn_character2_unit_id}) {
            if (cria < 0 || clase_de[cria] < 0) continue;
            for (int v = 0; v < n; ++v) {
                const int* f = vistas + 4 * v;
                const int dx = c.x - f[2], dy = c.y - f[3];
                if (pareja[v] || f[0] != clase_de[cria] || f[1] != int((c.side & 1) == 0) || dx * dx + dy * dy > 4000 * 4000) continue;
                pareja[v] = 1;
                hay = true;
            }
        }
        return hay;
    }

    // Muerte de verdad: la próxima vez que avance el espejo, deja lo que tenga que dejar.
    void muere(CharacterSlot& c) {
        auto& cola = root->state.hit_queue;
        if (cola.hit_count >= BW_MAX_HIT_QUEUE) return;
        auto& q = cola.hits[cola.hit_count++];
        q = QueuedHit{};
        q.kind = QueuedHitKind::DRAIN;
        q.target_id = c.id;
        q.amount = c.hp.hit_points + c.hp.shield;
    }

    // vistas: n filas [clase, mía, x, y]. clase_de: a qué clase de la visión pertenece cada tropa del simulador (-1 = no se
    // reconoce). Recoloca las que coinciden, borra las que llevan ``paciencia`` miradas sin verse y marca en ``pareja`` las
    // vistas que el espejo no tiene.
    void alinear(int n, const int* vistas, const int* clase_de, int paciencia, int* pareja) {
        auto& st = root->state;
        std::fill_n(pareja, n, 0);
        // Las que cavan (Minero, Excavadora) solo se ven al asomar: si se ve una donde esta iba a salir, ya ha llegado. Mientras
        // cava no se ve, así que tampoco cuenta como desaparecida.
        std::vector<char> llega(size_t(n), 0);
        tropas(*root, [&](int, CharacterSlot& c) {
            if (c.state != GridEntityState::SPAWN_PATHFIND) return;
            const int otra = ct.tables.units[size_t(c.unit_id)].spawn_pathfind_morph_unit_id;
            const int clase = otra >= 0 ? clase_de[otra] : clase_de[c.unit_id];
            for (int v = 0; v < n; ++v) {
                const int* f = vistas + 4 * v;
                const int dx = c.movement.explicit_x - f[2], dy = c.movement.explicit_y - f[3];
                if (llega[size_t(v)] || f[0] != clase || f[1] != int((c.side & 1) == 0) || dx * dx + dy * dy > 3000 * 3000) continue;
                llega[size_t(v)] = 1;
                pareja[v] = 1;
                c.x = c.prev_x = c.movement.explicit_x;
                c.y = c.prev_y = c.movement.explicit_y;
                c.movement.route.count = std::min<int16_t>(c.movement.route.count, 1);    // el camino va del final al principio
                c.movement.waypoint_reached = 1;
                return;
            }
        });
        struct Par { int d, e, v; };
        std::vector<Par> pares;
        std::vector<int> ranuras;
        for (int i = 0; i < st.holder.live_count; ++i) {
            const auto& er = st.holder.live[i];
            if (er.kind != KIND_CHARACTER) continue;
            const auto& c = st.characters[er.slot];
            if (!c.alive || c.is_tower || clase_de[c.unit_id] < 0 || c.state == GridEntityState::SPAWN_PATHFIND) continue;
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
        for (auto it = faltas.begin(); it != faltas.end();) {      // las que ya no están en el tablero
            bool sigue = false;
            for (int i = 0; i < st.holder.live_count && !sigue; ++i) sigue = st.holder.live[i].id == it->first;
            it = sigue ? std::next(it) : faltas.erase(it);
        }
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
            // Una suya invisible (Fantasma Real) no se ve, pero sigue ahí: se recuerda hasta que pegue en el espejo o pase un buen rato.
            if (cuenta(er.id, true) >= 1 && se_ven_sus_crias(c, n, vistas, clase_de, pareja)) {
                muere(c);
                ++borradas;
                continue;
            }
            const bool oculta = (c.side & 1) && invisible(c);
            const bool tesla = (c.side & 1) && se_esconde(c);
            if (tesla && c.timers.hide_counter_ms != 0) { cuenta(er.id, false) = 0; continue; }      // ahí sigue, hasta que se le acabe el tiempo
            if (++cuenta(er.id, true) < (oculta ? 20 * paciencia : tesla ? 2 * paciencia : paciencia) || !c.has_hit_points) continue;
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

#include "v4.hpp"
};
}  // namespace

extern "C" {
CRSIM_V2_API Espejo* espejo_crear(const CrSimV2Tables* t) { return new Espejo(t); }
CRSIM_V2_API void espejo_libre(Espejo* e) { delete e; }
// formas: de mis 8 cartas, 0 normal, 1 evolución, 2 héroe. costumbre: [125][2][126], tiene que durar lo que dure el espejo.
CRSIM_V2_API void espejo_vuelve(Espejo* e) {
    crsim_v2_battle_clone_active(e->ahora_mismo.get(), e->root.get());
    e->root->have_terminal = false;
    e->herida_de = e->salto[0]; e->herida_id = e->salto[1]; e->herida_hasta = e->salto[2];
}
CRSIM_V2_API int espejo_inicio(Espejo* e, const int* mazo, const int* formas, const float* costumbre) {
    e->costumbre = costumbre;
    return e->inicio(mazo, formas) ? 0 : -1;
}
CRSIM_V2_API int espejo_tick(Espejo* e) { return e->root->state.tick; }
CRSIM_V2_API int espejo_acabada(Espejo* e) { return e->root->have_terminal; }
CRSIM_V2_API int espejo_avanza(Espejo* e, int ticks, int n, const int* v, const int* clase, const float* vida) {
    return e->avanza(ticks, n, v, clase, vida);
}
CRSIM_V2_API int espejo_mano(Espejo* e, const int* c, int sigue, int elixir) { return e->mano(c, sigue, elixir); }
CRSIM_V2_API int espejo_mi_carta(Espejo* e, int base, int cierta) { return e->mi_carta(base, cierta); }
CRSIM_V2_API int espejo_mia(Espejo* e, int hueco, int casilla) { return e->mia(hueco, casilla); }
CRSIM_V2_API int espejo_rival(Espejo* e, int base, int x, int y, int herida, int forma) {
    return e->rival(base, x, y, herida, forma);
}
CRSIM_V2_API int espejo_olvida(Espejo* e, int base, int clase, int x, int y, int pagada, const int* clase_de) {
    return e->olvida(base, clase, x, y, pagada, clase_de);
}
// Le quita (o le da) elixir al rival: diezmilésimas. Los hechizos que tira no se ven.
CRSIM_V2_API void espejo_gasta(Espejo* e, int cuanto, int tope) {
    auto& x = e->root->state.match.sides[1].elixir;
    x = std::clamp(x - cuanto, 0, tope);
}
CRSIM_V2_API int espejo_mia_vista(Espejo* e, int base, int x, int y, int herida, int forma) {
    return e->mia_vista(base, x, y, herida, forma);
}
CRSIM_V2_API void espejo_alinear(Espejo* e, int n, const int* v, const int* clase, int paciencia, int* pareja) {
    e->alinear(n, v, clase, paciencia, pareja);
}
CRSIM_V2_API void espejo_torres(Espejo* e, const float* vida) { e->torres(vida); }
CRSIM_V2_API int espejo_ver(Espejo* e, uint32_t* palabras, uint32_t* efectos) {
    return e->pack(*e->root, 0, palabras, efectos);
}
// Lo que creo que tiene el rival: su elixir (100.000 = 10) y, de sus 8 cartas, [carta, 1 si la tiene en la mano]. 0: sin ver.
CRSIM_V2_API int espejo_del_rival(Espejo* e, int* s) {
    auto& ms = e->root->state.match.sides[1];
    for (int i = 0; i < 8; ++i) { s[2 * i] = e->known[i]; s[2 * i + 1] = ms.hand.slot_of(i) >= 0; }
    return ms.elixir;
}
CRSIM_V2_API void espejo_cuentas(Espejo* e, int* s) {
    s[0] = e->borradas; s[1] = e->movidas; s[2] = e->sin_pareja; s[3] = e->salvadas;
}
// Mis cuatro cartas de la mano, según el espejo (0: hueco vacío).
CRSIM_V2_API void espejo_mi_mano(Espejo* e, int* s) {
    const auto& h = e->root->state.match.sides[0].hand;
    for (int k = 0; k < 4; ++k) s[k] = unsigned(h.slots[k]) < 8 ? e->mi_mazo[h.slots[k]] : 0;
}
// La partida en el formato de crforge (ver v4.hpp): 7024 números y las 2307 jugadas, 1 si se puede.
// adelante: cómo estará de aquí a esos ticks si nadie tira nada más. mano: mis cuatro cartas entonces.
CRSIM_V2_API void espejo_v4(Espejo* e, const int* const* voc, int nivel, float escala, int adelante, int* o, uint8_t* m, int* mano) {
    const int hd = e->herida_de, hi = e->herida_id, hh = e->herida_hasta;
    if (adelante > 0) {
        const float viva[6] = {1, 1, 1, 1, 1, 1};
        crsim_v2_battle_clone_active(e->root.get(), e->ahora_mismo.get());
        if (e->avanza(adelante, 0, nullptr, nullptr, viva) || e->root->have_terminal) {
            crsim_v2_battle_clone_active(e->ahora_mismo.get(), e->root.get());
            adelante = 0;
        }
    }
    e->v4({voc[0], voc[1], voc[2], voc[3], voc[4], voc[5], nivel, escala}, o, m);
    espejo_mi_mano(e, mano);
    if (adelante > 0) crsim_v2_battle_clone_active(e->ahora_mismo.get(), e->root.get());
    e->herida_de = hd; e->herida_id = hi; e->herida_hasta = hh;
}
// Adelanta el espejo entero esos ticks, para pensar desde cuando caiga la carta. Devuelve 1 si lo hizo; entonces hay que llamar a espejo_vuelve antes de
// nada más (espejo_v4 y espejo_prueba usan la misma copia).
CRSIM_V2_API int espejo_salta(Espejo* e, int ticks) {
    if (ticks <= 0 || e->root->have_terminal) return 0;
    e->salto[0] = e->herida_de; e->salto[1] = e->herida_id; e->salto[2] = e->herida_hasta;
    const float viva[6] = {1, 1, 1, 1, 1, 1};
    crsim_v2_battle_clone_active(e->root.get(), e->ahora_mismo.get());
    if (!e->avanza(ticks, 0, nullptr, nullptr, viva) && !e->root->have_terminal) return 1;
    espejo_vuelve(e);
    return 0;
}
// Prueba una jugada en una copia: se tira dentro de ``adelante`` ticks y se mira cómo queda ``ticks`` después, si nadie tira nada más. hueco: desde 1; 0,
// esperar. Deja la partida contada para CR-Kata (palabras) y en el formato de crforge (o y m). 0: sigue; 1: gano; 2: pierdo; 3: empate; -1: no se puede.
CRSIM_V2_API int espejo_prueba(Espejo* e, const int* const* voc, int nivel, float escala, int adelante, int hueco, int casilla, int ticks,
                               uint32_t* palabras, int* o, uint8_t* m) {
    const int hd = e->herida_de, hi = e->herida_id, hh = e->herida_hasta;
    const auto ids = e->v4_ids, heridas = e->v4_heridas;
    const auto antes = e->v4_antes, previo = e->v4_previo;
    const int tick = e->v4_tick, tick_previo = e->v4_tick_previo, vez = e->v4_veces;
    crsim_v2_battle_clone_active(e->root.get(), e->ahora_mismo.get());
    const float viva[6] = {1, 1, 1, 1, 1, 1};
    int queda = adelante > 0 ? e->avanza(adelante, 0, nullptr, nullptr, viva) : 0;
    if (!queda && !e->root->have_terminal && hueco) queda = crsim_v2_battle_submit_action(e->root.get(), 0, hueco, casilla, nullptr);
    if (!queda && !e->root->have_terminal) queda = crsim_v2_battle_step(e->root.get(), ticks);
    queda = queda ? -1 : e->pack(*e->root, 0, palabras);
    if (!queda) e->v4({voc[0], voc[1], voc[2], voc[3], voc[4], voc[5], nivel, escala}, o, m);
    crsim_v2_battle_clone_active(e->ahora_mismo.get(), e->root.get());
    e->root->have_terminal = false;
    e->v4_ids = ids; e->v4_heridas = heridas; e->v4_antes = antes; e->v4_previo = previo;
    e->v4_tick = tick; e->v4_tick_previo = tick_previo; e->v4_veces = vez;
    e->herida_de = hd; e->herida_id = hi; e->herida_hasta = hh;
    return queda;
}
// Cuántas filas hay de cada cosa y cómo se llaman: 0 cartas, 1 tropas, 2 proyectiles, 3 áreas, 4 efectos.
CRSIM_V2_API int espejo_filas(const CrSimV2Tables* t, int que) {
    const auto& b = t->tables;
    return int(que == 0 ? b.cards.size() : que == 1 ? b.units.size() : que == 2 ? b.projectiles.size() : que == 3 ? b.area_effects.size() : b.buffs.size());
}
CRSIM_V2_API int espejo_fila(const CrSimV2Tables* t, int que, int i, char* s, int n) {
    const auto& b = t->tables;
    const auto k = size_t(i);
    const auto v = b.str(que == 0 ? b.cards[k].name : que == 1 ? b.units[k].name : que == 2 ? b.projectiles[k].name
                         : que == 3 ? b.area_effects[k].name : b.buffs[k].name);
    const int c = std::min(n - 1, int(v.size()));
    std::memcpy(s, v.data(), size_t(c));
    s[c] = 0;
    return c;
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
