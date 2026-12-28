// Cuenta la partida del espejo en el formato público de crforge (esquema 4), el que leen las redes Ss-babaaini y Mastermind.
// Va dentro de ``Espejo``. Descripción del formato: documentación "Environment" de crforge. Yo soy el lado 0, y mi x ya crece
// hacia la derecha de mi pantalla: no hay que girar nada.
static constexpr int V4_CABECERA = 224, V4_FILA = 34, V4_FILAS = 200, V4_TOTAL = V4_CABECERA + V4_FILA * V4_FILAS;

struct Jugada { int carta, tick, x, y, tipo; };              // una carta del rival, como se vio
std::vector<Jugada> jugadas;
std::vector<int> v4_ids, v4_heridas;                         // tropas ya nombradas, y las que ya han enseñado su vida
struct Sitio { int id, x, y; };
std::vector<Sitio> v4_antes, v4_previo;                      // dónde estaba cada una en la última mirada, y en la de antes
int v4_tick = -1, v4_tick_previo = -1, v4_veces = 0;

void v4_inicio() { jugadas.clear(); v4_ids.clear(); v4_heridas.clear(); v4_antes.clear(); v4_previo.clear(); v4_tick = v4_tick_previo = -1; v4_veces = 0; }

int v4_id(int id) {
    const auto it = std::find(v4_ids.begin(), v4_ids.end(), id);
    if (it != v4_ids.end()) return int(it - v4_ids.begin());
    v4_ids.push_back(id);
    return int(v4_ids.size()) - 1;
}

// voc: número de cada fila en el vocabulario de la red (cartas, tropas, proyectiles, áreas, efectos). tapada: si la tropa no
// enseña su vida hasta que le pegan. escala: cuánta más vida hay al nivel con el que aprendió la red que al 11.
struct Voc { const int *carta, *tropa, *proyectil, *area, *efecto, *tapada; int nivel; float escala; };

void v4(const Voc& voc, int32_t* o, uint8_t* m) {
    auto& st = root->state;
    const auto& eng = *root->engine;
    const auto& tbl = ct.tables;
    const auto& banderas = eng.entity_flags();
    const auto &yo = st.match.sides[0], &el = st.match.sides[1];
    const auto& reloj = st.match.timeline;
    const auto vida = [&](int v) { return v <= 0 ? 0 : std::max(1, int(std::lround(double(v) * voc.escala))); };
    const auto carta = [&](int i) { return unsigned(i) < 8 && yo.deck[i].card_id >= 0 ? voc.carta[yo.deck[i].card_id] : -1; };
    std::fill_n(o, V4_TOTAL, 0);
    std::fill_n(m, 2307, uint8_t(0));
    m[0] = 1;

    TowerReadout tw{};
    read_detailed_towers(eng, st, tw);
    const TowerSlots t(tw);
    o[0] = st.tick;
    o[2] = std::clamp(yo.elixir, 0, 100000);
    o[3] = eng.promised_elixir(st, 0) * ELIXIR_SCALE;
    o[4] = tw.b_crowns;
    o[5] = tw.r_crowns;
    o[6] = std::max(0, yo.hand.cooldown_ms);
    const int libre = yo.elixir - o[3];
    for (int k = 0; k < 4; ++k) {
        const int i = yo.hand.slots[k];
        o[7 + k] = carta(i);
        if (o[7 + k] < 0) continue;
        o[11 + k] = yo.item(i).cost;
        o[15 + k] = st.cmd_trackers[0].is_pending(0, i, st.tick);
        o[97 + k] = yo.item(i).field;
        if (!o[15 + k] && st.tick >= st.match.start_cooldown_ticks && libre >= o[11 + k] * ELIXIR_SCALE) eng.legal_tile_mask(st, 0, k, m + 1 + 576 * k, true, 11);
    }
    for (int k = 0; k < 4; ++k) o[188 + k] = k < yo.hand.queue_size ? carta(yo.hand.queue[k]) : -1;
    o[19] = o[188];
    for (int i = 0; i < 8; ++i) {
        o[20 + i] = carta(i);
        o[28 + i] = o[200 + i] = -1;
        o[81 + i] = yo.slot_flags[i];
        o[89 + i] = yo.evolution_counts[i];
        o[192 + i] = voc.nivel;
    }
    int vistas = 0;                                          // las cartas del rival, en el orden en que salieron
    for (const auto& j : jugadas) {
        if (std::find(o + 28, o + 28 + vistas, voc.carta[j.carta]) != o + 28 + vistas || vistas == 8) continue;
        if (std::find(known, known + 8, ct.map_table_card(j.carta)) != known + 8) o[28 + vistas++] = voc.carta[j.carta];
    }
    // La cabecera las quiere rey, izquierda, derecha; ``ranuras_torres`` da izquierda, derecha, rey.
    for (int i = 0; i < 6; ++i) {
        const int s = t.slot[i / 3 * 3 + (i % 3 + 2) % 3];
        if (s < 0) continue;
        o[36 + 2 * i] = st.characters[s].alive ? vida(st.characters[s].hp.hit_points) : 0;
        o[37 + 2 * i] = vida(st.characters[s].hp.maximum);
    }
    o[50] = 5;
    o[51] = 20;
    o[54] = v4_veces++;
    o[55] = reloj.time_ms;
    o[56] = reloj.section;
    o[57] = reloj.section_type;
    o[58] = reloj.section_left_ms();
    o[59] = reloj.full_bar_ms;
    o[60] = reloj.overtime();
    o[61] = std::max(0, st.match.start_cooldown_ticks - st.tick);
    for (int k = 0; k < 4; ++k) o[65 + 4 * k] = -1;
    for (int i = 0; i < st.commands.count; ++i) {
        const auto& c = st.commands.items[i];
        if (c.executed || (c.side & 1) || c.card_id < 0 || o[53] >= 4) continue;
        int* f = o + 65 + 4 * o[53]++;
        f[0] = voc.carta[c.card_id]; f[1] = c.x; f[2] = c.y;
        f[3] = std::max(0, c.run_tick - st.tick);
    }
    for (int k = 0; k < 2; ++k) { int* f = o + 101 + 6 * k; f[0] = f[1] = f[4] = -1; }
    o[114] = int(jugadas.size());
    o[115] = std::clamp(el.elixir, 0, 100000);
    for (int k = 0; k < 8; ++k) {
        int* f = o + 116 + 9 * k;
        if (k >= int(jugadas.size())) { f[0] = f[1] = f[2] = f[4] = f[5] = f[8] = -1; continue; }
        const auto& j = jugadas[jugadas.size() - 1 - size_t(k)];
        f[0] = f[1] = voc.carta[j.carta];
        f[3] = f[8] = std::max(1, st.tick - j.tick);
        f[4] = j.x; f[5] = j.y; f[6] = j.tipo; f[7] = 3;
    }

    std::vector<Sitio> ahora;
    if (st.tick != v4_tick) {                                // si se pregunta dos veces en el mismo instante, van igual de rápido
        v4_previo = std::move(v4_antes);
        v4_tick_previo = v4_tick;
    }
    const float paso5 = v4_tick_previo < 0 || st.tick <= v4_tick_previo ? 0.f : 5.f / float(st.tick - v4_tick_previo);
    const auto fila = [&](int id, int tipo, int lado, int row, int x, int y, int nivel) -> int* {
        if (o[48] >= V4_FILAS) { ++o[49]; return nullptr; }
        int* f = o + V4_CABECERA + V4_FILA * o[48]++;
        f[0] = v4_id(id); f[1] = tipo; f[2] = lado; f[3] = row; f[4] = x; f[5] = y; f[11] = nivel;
        f[14] = f[23] = f[25] = f[27] = f[33] = -1;
        ahora.push_back({id, x, y});
        for (const auto& a : v4_previo) {
            if (a.id != id) continue;
            f[12] = int(std::lround((x - a.x) * paso5));
            f[13] = int(std::lround((y - a.y) * paso5));
        }
        return f;
    };
    const auto blanco = [&](int* f, int id) {
        if (id <= 0) return;
        for (int i = 0; i < st.holder.live_count; ++i) {
            const auto& er = st.holder.live[i];
            if (er.id != id || er.kind != KIND_CHARACTER || !st.characters[er.slot].alive) continue;
            f[14] = v4_id(id); f[15] = st.characters[er.slot].x; f[16] = st.characters[er.slot].y;
        }
    };
    for (int i = 0; i < st.holder.live_count; ++i) {
        const auto& er = st.holder.live[i];
        if (er.kind != KIND_CHARACTER) continue;
        const auto& c = st.characters[er.slot];
        const auto& u = tbl.units[size_t(c.unit_id)];
        const int lado = c.side & 1;
        if (!c.alive || (lado && c.state == GridEntityState::WAITING_TO_DEPLOY)) continue;
        const bool cava = c.state == GridEntityState::SPAWN_PATHFIND ||
                          (c.state == GridEntityState::INGAME_PATHFIND && !u.ingame_pathfind_visible);
        int* f = fila(er.id, c.is_tower ? 2 : 1, lado, voc.tropa[c.unit_id], c.x, c.y, voc.nivel);
        if (!f) continue;
        f[9] = c.state;
        if (lado && cava) {                                  // del rival, bajo tierra solo se ve el rastro
            f[3] = f[6] = f[7] = f[8] = f[11] = -1;
            f[10] = 1 | 2 | 8;
            continue;
        }
        if (c.has_hit_points) {
            f[6] = vida(c.hp.hit_points); f[7] = vida(c.hp.maximum); f[8] = vida(c.hp.shield);
            auto& her = v4_heridas;
            if (lado && !c.is_tower && voc.tapada[c.unit_id] && std::find(her.begin(), her.end(), er.id) == her.end()) {
                if (c.hp.hit_points < c.hp.maximum) her.push_back(er.id);
                else f[6] = f[8] = -1;
            }
        }
        const bool baja = u.hides_when_not_attacking && move::HideHandler::hidden(c.timers.hide_counter_ms, u.hide_time_ms);
        const bool dormida = (c.flags & banderas.inactive) != 0;
        f[10] = 1 | (baja || cava) << 1 | (!c.is_tower && invisible(c)) << 2 | cava << 3 | c.air << 4 |
                (c.building || c.is_tower) << 5 | u.king << 6 | c.is_clone << 7 | (c.is_tower && !dormida) << 8 |
                ((c.flags & banderas.no_move) != 0) << 9 | ((c.flags & banderas.no_attack) != 0) << 10 | c.charged << 11;
        blanco(f, c.reference_id);
        f[17] = std::max(0, c.deploy_countdown);
        f[18] = std::max(0, c.targeting.attack_timer_ms);
        f[19] = std::max(0, c.targeting.load_timer_ms);
        int lento[BW_MAX_BUFFS + 1]{}, flojo[BW_MAX_BUFFS + 1]{}, n = 0;
        struct Efecto { int grupo, id, ms; };
        std::vector<Efecto> efectos;
        for (int k = 0; k < c.buffs.count; ++k) {
            const auto& b = c.buffs.at(st.buff_pool, k);
            if (b.finished || b.buff_id < 0) continue;
            const auto& r = tbl.buffs[size_t(b.buff_id)];
            lento[n] = r.speed_multiplier;
            flojo[n++] = r.hit_speed_multiplier;
            const auto s = ct.buff_status_flags[size_t(b.buff_id)];
            const bool para = s & (BUFF_STAT_FROZEN | BUFF_STAT_STUNNED);
            efectos.push_back({para ? 0 : r.speed_multiplier < 0 || r.hit_speed_multiplier < 0 ? 1 : b.remaining_ms >= 0 ? 2 : 3,
                               voc.efecto[b.buff_id], b.remaining_ms});
        }
        f[20] = move::SpeedBudget::speed_modifier(lento, n, 100);
        f[21] = move::SpeedBudget::speed_modifier(flojo, n, 100);
        std::stable_sort(efectos.begin(), efectos.end(), [](const Efecto& a, const Efecto& b) { return a.grupo < b.grupo; });
        f[22] = n;
        for (int k = 0; k < std::min(n, 3); ++k) { f[23 + 2 * k] = efectos[size_t(k)].id; f[24 + 2 * k] = std::max(-1, efectos[size_t(k)].ms); }
    }
    for (int i = st.holder.live_count - 1; i >= 0; --i) {
        const auto& er = st.holder.live[i];
        if (er.kind == KIND_PROJECTILE) {
            const auto& p = st.projectiles[er.slot].state;
            if (p.is_removable()) continue;
            int* f = fila(er.id, 3, p.side & 1, voc.proyectil[p.row_index], p.x, p.y, voc.nivel);
            if (!f) continue;
            f[9] = -1; f[10] = 1;
            blanco(f, p.target_id);
            f[29] = p.aim_x; f[30] = p.aim_y;
        } else if (er.kind == KIND_AREA_EFFECT) {
            const auto& a = st.areas[er.slot].state;
            if (a.is_removable()) continue;
            int* f = fila(er.id, 4, a.side & 1, voc.area[a.row_index], a.x, a.y, voc.nivel);
            if (!f) continue;
            f[9] = -1; f[10] = 1 | a.is_clone << 7;
            f[31] = std::max(0, a.countdown);
            f[32] = a.radius_now(tbl.area_effects[size_t(a.row_index)]);
        }
    }
    v4_antes = std::move(ahora);
    v4_tick = st.tick;
}
