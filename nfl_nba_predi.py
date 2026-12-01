import os
import gradio as gr
import numpy as np
import pandas as pd
import requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nflreadpy as nfl
from scipy.stats import poisson
import subprocess
import threading
import time

# ==========================================
# 1. LIVE ESPN API ENDPOINTS & CONFIG
# ==========================================
SEASON = 2026
ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NFL_PREDI/3.4"}

ESPN_TEAM_NORM = {
    "WSH": "WAS",
    "JAC": "JAX",
    "LAR": "LA"
}

def norm_team(abbr):
    a = str(abbr).upper().strip()
    return ESPN_TEAM_NORM.get(a, a)

# Verified 2026-27 Season-Ending IR / Long-Term Out players across EVERY position
SEASON_OUT_PLAYERS = {
    # QB
    "Drake Maye": "Out / IR (Fractured Ankle)",
    "Jalen Hurts": "Out for Season (Blood Clot)",
    "Jaxson Dart": "Out for Season (Knee)",
    "Gardner Minshew": "Out for Season (Torn UCL / Elbow)",
    "Graham Mertz": "Out for Season (Knee)",
    "Matthew Caldwell": "Out for Season",
    "Tyler Huntley": "Out / IR (Toe)",
    "Skylar Thompson": "Out / IR",
    "Malik Willis": "Out / IR (Groin / Core)",
    # RB / FB
    "Trey Benson": "Out for Season (Knee)",
    "TreVeyon Henderson": "Out / IR (Illness — No Timetable)",
    "Jeremy McNichols": "Out for Season (Foot)",
    "Brittain Brown": "Out for Season (Concussion)",
    "Chip Trayanum": "Out for Season (Neck)",
    "Robbie Ouzts": "Out for Season (Neck)",
    "Trayveon Sermon": "Out / IR",
    # WR
    "Terry McLaurin": "Out for Season (Knee)",
    "Jayden Reed": "Out for Season (Neck)",
    "Ricky Pearsall": "Out for Season (Knee)",
    "Jayden Higgins": "Out for Season (Knee)",
    "Calvin Austin III": "Out for Season (Knee)",
    "Johnny Wilson": "Out for Season (Knee)",
    "Jake Bobo": "Out for Season (Knee)",
    "Gunner Olszewski": "Out for Season (Achilles)",
    "Chris Brazzell": "Out for Season (Knee)",
    "Tyquan Thornton": "Out for Season (Ankle)",
    "Jimmy Holiday": "Out for Season (Quad)",
    "Jaylin Lane": "Out for Season (Ankle)",
    "Michael Wilson": "Out / IR (Neck)",
    "Kendrick Bourne": "Out / IR (Lower Leg)",
    "Jalen Brooks": "Out / IR (Wrist)",
    # TE
    "Jake Tonges": "Out for Season (Knee)",
    "Elijah Arroyo": "Out for Season (Shoulder)",
    "Durham Smythe": "Out / IR (Achilles)",
    "Kenny Yeboah": "Out for Season",
    "Princeton Fant": "Out for Season (Knee)",
    "John Michael Gyllenborg": "Out for Season (Knee)",
    "Julian Hill": "Out for Season (Knee)",
    "Jaren Kanak": "Out for Season (Pectoral)",
    # OL
    "Anton Harrison": "Out for Season (Knee)",
    "Paris Johnson Jr.": "Out for Season (Biceps)",
    "Chase Bisontis": "Out for Season (Knee)",
    "Matt Hennessy": "Out for Season (Neck)",
    "Michael Deiter": "Out for Season (Quad)",
    "Matt Waletzko": "Out for Season (Knee)",
    "Mason Richman": "Out for Season (Knee)",
    "Michael Onwenu": "Out for Season (Ankle)",
    "Nick Zakelj": "Out for Season",
    "Branson Taylor": "Out / IR (Ankle)",
    "Dan Pinter": "Out / IR (Knee)",
    # DL / EDGE
    "Aidan Hutchinson": "Out for Season (Torn ACL)",
    "Brian Burns": "Out for Season (Knee)",
    "Javon Kinlaw": "Out for Season (Knee)",
    "Daron Payne": "Out for Season (Foot)",
    "Poona Ford": "Out for Season (Biceps)",
    "DaVon Hamilton": "Out for Season (Quad)",
    "Alex Wright": "Out for Season (Achilles)",
    "Dylan Horton": "Out for Season (Achilles)",
    "Alfred Collins": "Out for Season (Knee)",
    "Roy Robertson-Harris": "Out for Season (Achilles)",
    "Kaleb Proctor": "Out for Season (Knee)",
    "Elijah Chatman": "Out for Season (Quad)",
    "Kelvin Gilliam": "Out for Season (Triceps)",
    "Matt Henningsen": "Out for Season (Achilles)",
    "Ali Gaye": "Out for Season (Knee)",
    "Eddie Walls": "Out for Season (Leg)",
    "Daniel Rickert": "Out for Season (Knee)",
    "Kingsley Jonathan": "Out for Season (Thigh)",
    "Mikail Kamara": "Out for Season (Knee)",
    "K.J. Henry": "Out for Season",
    "Tanoh Kpassagnon": "Out for Season",
    "Jaylen Harrell": "Out for Season (Knee)",
    "Da'Shawn Hand": "Out / IR (Quadriceps)",
    # LB
    "Jordan Burch": "Out for Season (Torn MCL)",
    "Jalon Walker": "Out / IR (ACL)",
    "Tavius Robinson": "Out / IR (Pectoral)",
    "Tony Fields II": "Out for Season",
    "Nephi Sewell": "Out for Season (Leg)",
    "Ruben Hyppolite II": "Out for Season (Shoulder)",
    "Edefuan Ulofoshio": "Out for Season (Biceps)",
    "Levelle Bailey": "Out for Season (Leg)",
    "K.C. Ossai": "Out for Season",
    "Andrew Farmer": "Out for Season (Back)",
    "Milo Eifler": "Out for Season",
    # DB (CB / S)
    "Eric Murray": "Out for Season (Elbow)",
    "Will Johnson": "Out for Season (Neck)",
    "Damarri Mathis": "Out for Season (Leg)",
    "Jarrick Bernard-Converse": "Out for Season (Knee)",
    "Tre Brown": "Out for Season (Finger)",
    "Thaddeus Dixon": "Out for Season (Achilles)",
    "Darrick Forrest": "Out for Season",
    "Joey Blount": "Out for Season (Neck)",
    "Dallis Flowers": "Out for Season (Leg)",
    "Rico Payton": "Out for Season",
    "Dylan McMahon": "Out / IR",
    "Jammie Robinson": "Out / IR",
    # K / P
    "Blake Grupe": "Out for Season (Knee)",
    "Tommy Townsend": "Out / IR (Knee / Achilles)",
    "Tyler Loop": "Out / IR (Groin)",
}

# Multi-week IR stints with expected return windows
WEEKLY_INJURY_OVERRIDES = {
    "Lamar Jackson": {wk: "Out / IR (Thumb — Est. Return Wk 16)" for wk in range(10, 16)},
    "Brian Robinson Jr.": {wk: "Out / IR (Hamstring — Est. Return Wk 14)" for wk in range(10, 14)},
    "Jordan Addison": {wk: "Out (Thumb Surgery — Est. Return Wk 15)" for wk in range(11, 15)},
    "Andrew Wingard": {wk: "Out / IR (Wrist — Est. Return Wk 15)" for wk in range(11, 15)},
    "Coleman Shelton": {wk: "Out / IR (Hamstring — Est. Return Wk 16)" for wk in range(11, 16)},
    "Davante Adams": {10: "Out / IR (Hamstring)", 11: "Out / IR (Hamstring)"},
    "Dyami Brown": {wk: "Out / IR (Calf — Est. Return Wk 13)" for wk in range(10, 13)},
    "Jaydon Blue": {10: "Out / IR (Ankle)", 11: "Out / IR (Ankle)", 12: "Out / IR (Ankle)"},
}

QB_STARTER_OVERRIDES = {}

STAT_COLS = [
    "passing_yards", "attempts", "completions",
    "rushing_yards", "carries", "receiving_yards",
    "receptions", "rushing_tds", "receiving_tds"
]

MILESTONES = {
    "QB_PY": [175, 200, 225, 250, 275],
    "QB_ATT": [25, 28, 30, 33, 36],
    "QB_CMP": [16, 18, 20, 22, 25],
    "QB_RY": [10, 20, 30, 40],
    "RB_RY": [30, 40, 50, 65, 80],
    "RB_CAR": [3, 6, 8, 10, 12, 15],
    "RB_RECY": [10, 15, 25, 35],
    "REC_CNT": [2, 3, 4, 5, 6, 7],
    "REC_YDS": [25, 30, 40, 50, 60, 75, 90],
}

# ==========================================
# 2. LIVE ESPN DATA FETCHER (SCOREBOARD, BOXSCORES, INJURIES, ROSTERS)
# ==========================================
def fetch_espn_live_state():
    print("Connecting to live ESPN 2026-27 NFL API...")
    sb_resp = requests.get(f"{ESPN_BASE}/scoreboard", headers=HEADERS, timeout=10).json()
    current_week = int(sb_resp.get("week", {}).get("number", 11))

    espn_rows = []
    espn_injuries = {}
    espn_qbs = {}
    espn_rosters = {}
    week_schedules = {}
    week_game_lists = {}

    max_w = min(18, current_week + 1)
    for wk in range(1, max_w + 1):
        try:
            w_data = sb_resp if wk == current_week else requests.get(
                f"{ESPN_BASE}/scoreboard?dates={SEASON}&seasontype=2&week={wk}",
                headers=HEADERS, timeout=8
            ).json()
        except Exception:
            continue

        opp_map = {}
        games_list = ["All Games"]
        for ev in w_data.get("events", []):
            ev_id = ev.get("id")
            comp = ev.get("competitions", [{}])[0]
            competitors = comp.get("competitors", [])
            if len(competitors) < 2:
                continue

            home_c = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
            away_c = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
            home_tm = norm_team(home_c["team"]["abbreviation"])
            away_tm = norm_team(away_c["team"]["abbreviation"])

            opp_map[home_tm] = (away_tm, "vs")
            opp_map[away_tm] = (home_tm, "@")
            games_list.append(f"{away_tm} @ {home_tm}")

            state = ev.get("status", {}).get("type", {}).get("state", "pre")
            if (state in ["in", "post"] and wk >= max(1, current_week - 2)) or wk in [current_week, current_week + 1]:
                try:
                    summ = requests.get(f"{ESPN_BASE}/summary?event={ev_id}", headers=HEADERS, timeout=8).json()
                except Exception:
                    continue

                for tm_inj in summ.get("injuries", []):
                    for item in tm_inj.get("injuries", []):
                        ath_name = item.get("athlete", {}).get("displayName", "").strip()
                        status = item.get("status", "").strip()
                        det = item.get("details", {}).get("type", "")
                        if ath_name and status:
                            espn_injuries[(ath_name, wk)] = f"{status} ({det})" if det else status

                if state in ["in", "post"]:
                    for tm_box in summ.get("boxscore", {}).get("players", []):
                        tm_abbr = norm_team(tm_box.get("team", {}).get("abbreviation", ""))
                        opp_abbr = away_tm if tm_abbr == home_tm else home_tm
                        player_stats_map = {}

                        for cat in tm_box.get("statistics", []):
                            cat_name = cat.get("name", "")
                            labels = [lbl.upper() for lbl in cat.get("labels", [])]
                            for ath_entry in cat.get("athletes", []):
                                ath = ath_entry.get("athlete", {})
                                p_name = ath.get("displayName", "").strip()
                                pos = ath.get("position", {}).get("abbreviation", "")
                                vals = ath_entry.get("stats", [])
                                if not p_name or not vals:
                                    continue

                                rec = player_stats_map.setdefault(p_name, {
                                    "player_display_name": p_name,
                                    "position": pos,
                                    "team": tm_abbr,
                                    "opponent_team": opp_abbr,
                                    "week": wk,
                                    "season": SEASON,
                                    "season_type": "REG",
                                    **{c: 0.0 for c in STAT_COLS}
                                })
                                stat_dict = dict(zip(labels, vals))

                                if cat_name == "passing":
                                    ca = stat_dict.get("C/ATT", "0/0").split("/")
                                    rec["completions"] = float(ca[0]) if len(ca) == 2 and ca[0].isdigit() else 0.0
                                    rec["attempts"] = float(ca[1]) if len(ca) == 2 and ca[1].isdigit() else 0.0
                                    rec["passing_yards"] = float(stat_dict.get("YDS", 0) or 0)
                                elif cat_name == "rushing":
                                    rec["carries"] = float(stat_dict.get("CAR", 0) or 0)
                                    rec["rushing_yards"] = float(stat_dict.get("YDS", 0) or 0)
                                    rec["rushing_tds"] = float(stat_dict.get("TD", 0) or 0)
                                elif cat_name == "receiving":
                                    rec["receptions"] = float(stat_dict.get("REC", 0) or 0)
                                    rec["receiving_yards"] = float(stat_dict.get("YDS", 0) or 0)
                                    rec["receiving_tds"] = float(stat_dict.get("TD", 0) or 0)

                        espn_rows.extend(player_stats_map.values())

        week_schedules[wk] = opp_map
        week_game_lists[wk] = games_list

    # 3. Fetch live ESPN Active Rosters
    try:
        teams_data = requests.get(f"{ESPN_BASE}/teams", headers=HEADERS, timeout=8).json()
        for tm_entry in teams_data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", []):
            tm_obj = tm_entry.get("team", {})
            tm_id = tm_obj.get("id")
            tm_abbr = norm_team(tm_obj.get("abbreviation", ""))
            r_data = requests.get(f"{ESPN_BASE}/teams/{tm_id}/roster", headers=HEADERS, timeout=6).json()
            for grp in r_data.get("athletes", []):
                if grp.get("position") == "offense":
                    for ath in grp.get("items", []):
                        p_name = ath.get("displayName", "").strip()
                        p_pos = ath.get("position", {}).get("abbreviation", "")
                        if p_name:
                            espn_rosters[p_name] = tm_abbr
                            if p_pos == "QB":
                                espn_qbs[p_name] = tm_abbr
    except Exception as e:
        print(f"ESPN roster sync note: {e}")

    # 4. Fetch ESPN League-Wide Master Injury & IR Feed
    try:
        league_inj = requests.get(f"{ESPN_BASE}/injuries", headers=HEADERS, timeout=10).json()
        for tm_block in league_inj.get("injuries", []):
            for item in tm_block.get("injuries", []):
                ath_name = item.get("athlete", {}).get("displayName", "").strip()
                status = item.get("status", "").strip()
                det = item.get("details", {}).get("type", "")
                if ath_name and status:
                    label = f"{status} ({det})" if det else status
                    for w_idx in range(current_week, 19):
                        espn_injuries.setdefault((ath_name, w_idx), label)
    except Exception as e:
        print(f"ESPN master injury sync note: {e}")

    return current_week, pd.DataFrame(espn_rows), espn_injuries, espn_qbs, espn_rosters, week_schedules, week_game_lists


def load_all_live_data():
    curr_wk, espn_df, espn_inj, espn_qbs, espn_rosters, wk_sched, wk_games = fetch_espn_live_state()

    base_df = nfl.load_player_stats([SEASON]).to_pandas()
    if "season" in base_df.columns:
        base_df = base_df[base_df["season"] == SEASON].copy()
    if "season_type" in base_df.columns:
        base_df = base_df[base_df["season_type"] == "REG"].copy()
    if "recent_team" in base_df.columns and "team" not in base_df.columns:
        base_df["team"] = base_df["recent_team"]

    for col in STAT_COLS:
        if col not in base_df.columns:
            base_df[col] = 0.0
        base_df[col] = pd.to_numeric(base_df[col], errors="coerce").fillna(0.0)

    if not espn_df.empty:
        espn_weeks = set(espn_df["week"].unique())
        base_df = base_df[~base_df["week"].isin(espn_weeks)].copy()
        merged_df = pd.concat([base_df, espn_df], ignore_index=True)
    else:
        merged_df = base_df

    merged_df["total_tds"] = merged_df["rushing_tds"] + merged_df["receiving_tds"]

    qb_tg = merged_df[merged_df["position"] == "QB"].groupby(["team", "week"]).agg({
        "passing_yards": "sum", "attempts": "sum", "completions": "sum", "rushing_yards": "sum"
    }).reset_index()
    tm_qb_base = qb_tg.groupby("team").mean(numeric_only=True).to_dict(orient="index")

    tm_tds = merged_df.groupby(["team", "week"])["total_tds"].sum().reset_index().groupby("team")["total_tds"].mean().to_dict()
    def_tds = merged_df.groupby(["opponent_team", "week"])["total_tds"].sum().reset_index().groupby("opponent_team")["total_tds"].mean().to_dict()
    lg_tds = float(np.mean(list(def_tds.values()))) if def_tds else 2.5

    opp_wk = merged_df.groupby(["opponent_team", "week"]).agg({
        "passing_yards": "sum", "attempts": "sum", "completions": "sum",
        "rushing_yards": "sum", "carries": "sum", "receiving_yards": "sum", "receptions": "sum"
    }).reset_index()
    def_avgs = opp_wk.groupby("opponent_team").mean(numeric_only=True)
    lg_avgs = def_avgs.mean().replace(0, 1.0)
    def_mults = (def_avgs / lg_avgs).fillna(1.0)
    def_teams = sorted(list(def_mults.index))

    for qb_n, qb_t in QB_STARTER_OVERRIDES.items():
        espn_qbs[qb_n] = qb_t
        espn_rosters[qb_n] = qb_t

    return {
        "current_week": curr_wk,
        "weekly_df": merged_df,
        "espn_injuries": espn_inj,
        "espn_qbs": espn_qbs,
        "espn_rosters": espn_rosters,
        "week_schedules": wk_sched,
        "week_game_lists": wk_games,
        "TEAM_QB_BASELINES": tm_qb_base,
        "TEAM_AVG_TDS": tm_tds,
        "DEF_ALLOWED_TDS": def_tds,
        "LEAGUE_AVG_TDS": lg_tds,
        "DEF_AVGS": def_avgs,
        "DEF_MULTS": def_mults,
        "DEF_TEAMS": def_teams,
    }


STATE = load_all_live_data()
AVAILABLE_WEEKS = sorted(list(STATE["week_schedules"].keys()))
DEFAULT_WEEK = STATE["current_week"]

# ==========================================
# 3. HELPER, MILESTONE & SIMULATION FUNCTIONS
# ==========================================
def get_injury_status(player_name, week_num):
    week_num = int(week_num)
    if player_name in SEASON_OUT_PLAYERS:
        return True, SEASON_OUT_PLAYERS[player_name]
    if player_name in WEEKLY_INJURY_OVERRIDES and week_num in WEEKLY_INJURY_OVERRIDES[player_name]:
        return True, WEEKLY_INJURY_OVERRIDES[player_name][week_num]

    espn_stat = STATE["espn_injuries"].get((player_name, week_num))
    if espn_stat:
        if any(flag in espn_stat for flag in ["Out", "Doubtful", "Injured Reserve", "IR", "PUP", "Suspension"]):
            return True, f"ESPN: {espn_stat}"
        elif "Questionable" in espn_stat:
            return False, f"ESPN: {espn_stat}"
    return False, "Healthy"


def get_current_team(player_name, fallback_team="FA"):
    if player_name in STATE["espn_rosters"]:
        return STATE["espn_rosters"][player_name]
    return fallback_team


def get_players_by_pos(pos, week_num=DEFAULT_WEEK, hide_injured=True):
    df = STATE["weekly_df"]
    sub = df[df["position"] == pos].sort_values("week")
    counts = sub.groupby("player_display_name")["week"].count()
    valid = set(counts[counts >= 2].index.tolist())
    if not valid:
        valid = set(sub["player_display_name"].dropna().unique().tolist())

    hist_teams = sub.groupby("player_display_name")["team"].last().to_dict()

    if pos == "QB":
        for qb_name, tm_abbr in STATE["espn_qbs"].items():
            valid.add(qb_name)
            hist_teams[qb_name] = tm_abbr

    choices = []
    for name in sorted(valid):
        is_out, status_str = get_injury_status(name, week_num)
        if hide_injured and is_out:
            continue
        tm = get_current_team(name, hist_teams.get(name, "FA"))
        starts_on_curr_tm = len(sub[(sub["player_display_name"] == name) & (sub["team"] == tm)])
        backup_tag = " [New Team/Starter]" if (pos == "QB" and starts_on_curr_tm < 2) else ""
        inj_tag = f" [OUT: {status_str}]" if is_out else (" [Q]" if "Questionable" in status_str else "")
        choices.append((f"{name} ({tm}){backup_tag}{inj_tag}", name))
    return choices


def snap_to_half(val):
    if pd.isna(val) or val <= 0:
        return 0.5
    return round(float(val) * 2) / 2


def parse_line(text_val, default_proj):
    if text_val is None or str(text_val).strip() == "":
        return snap_to_half(default_proj)
    try:
        return float(str(text_val).strip())
    except ValueError:
        return snap_to_half(default_proj)


def weighted_avg(series, last_n=5, recent_weight=0.60):
    s = series.dropna()
    if s.empty:
        return 0.0
    return (recent_weight * float(s.tail(last_n).mean())) + ((1 - recent_weight) * float(s.mean()))


def simulate_stat(player_series, def_mult, team_fallback_avg=None, is_limited_qb=False, n_sims=10000):
    if is_limited_qb and team_fallback_avg is not None:
        personal_avg = float(player_series.mean()) if not player_series.empty else (team_fallback_avg * 0.85)
        base_weighted = (0.65 * (team_fallback_avg * 0.88)) + (0.35 * personal_avg) if not player_series.empty else (team_fallback_avg * 0.85)
        ssn_display = personal_avg if not player_series.empty else 0.0
    else:
        base_weighted = weighted_avg(player_series)
        ssn_display = float(player_series.mean()) if not player_series.empty else 0.0

    mean = base_weighted * float(def_mult)
    std = float(player_series.std()) if len(player_series) > 1 else 0.0
    if pd.isna(std) or std <= 0:
        std = max(1.0, mean * 0.26)
    sims = np.maximum(0, np.random.normal(loc=mean, scale=std, size=n_sims))
    return sims, ssn_display, base_weighted, mean


def calc_anytime_td(player_df, team, opp_team):
    player_tds_pg = weighted_avg(player_df["total_tds"])
    team_tds_pg = STATE["TEAM_AVG_TDS"].get(team, 2.5)
    td_share = min(0.65, player_tds_pg / max(0.5, team_tds_pg))
    opp_tds_allowed = STATE["DEF_ALLOWED_TDS"].get(opp_team, STATE["LEAGUE_AVG_TDS"])
    def_td_mult = opp_tds_allowed / max(0.5, STATE["LEAGUE_AVG_TDS"])
    expected_tds = (team_tds_pg * def_td_mult) * td_share
    anytime_td_prob = (1 - poisson.pmf(0, mu=expected_tds)) * 100
    multi_td_prob = (1 - poisson.cdf(1, mu=expected_tds)) * 100
    return anytime_td_prob, multi_td_prob, expected_tds, td_share * 100


def rate_milestone(pct):
    if pct >= 78.0:
        return "🔥 High-Prob Lock"
    elif pct >= 62.0:
        return "✅ Strong Leg"
    elif pct >= 48.0:
        return "👍 Solid Value"
    elif pct >= 33.0:
        return "⚠️ Moderate Risk"
    else:
        return "❄️ Longshot"


def build_milestone_table(milestone_groups):
    rows = []
    for stat_label, sims, thresholds in milestone_groups:
        for t in thresholds:
            hit_pct = float(np.mean(sims >= (t - 0.01))) * 100.0
            rows.append({
                "Alt-Line Milestone": f"**{stat_label} {t}+**",
                "Hit Probability": f"**{hit_pct:.1f}%**",
                "Parlay / Leg Rating": rate_milestone(hit_pct)
            })
    return pd.DataFrame(rows).to_markdown(index=False)


def build_game_td_matchup_table(team_a, team_b, week_num, highlight_player=None):
    week_num = int(week_num)
    df = STATE["weekly_df"]
    sub = df[(df["position"].isin(["RB", "WR", "TE", "QB"])) & (df["week"] < week_num)].sort_values("week")
    if sub.empty:
        sub = df[df["position"].isin(["RB", "WR", "TE", "QB"])].sort_values("week")

    target_teams = {team_a, team_b}
    rows = []
    for player_name, p_df in sub.groupby("player_display_name"):
        tm = get_current_team(player_name, p_df["team"].iloc[-1])
        if tm not in target_teams:
            continue
        opp = team_b if tm == team_a else team_a
        pos = p_df["position"].iloc[-1]
        is_out, inj_status = get_injury_status(player_name, week_num)
        if is_out:
            continue

        td_prob, multi_td_prob, exp_tds, td_share = calc_anytime_td(p_df, tm, opp)
        if (pos == "QB" and td_prob < 15.0) or td_prob < 7.5:
            continue

        name_disp = f"⭐ **{player_name}**" if player_name == highlight_player else f"**{player_name}**"
        status_disp = "🟢 Active" if inj_status == "Healthy" else f"⚠️ {inj_status}"
        verdict = "🔥 Strong TD Play" if td_prob >= 48.0 else ("👍 Solid TD Look" if td_prob >= 35.0 else "🎯 Longshot")

        rows.append({
            "Player": name_disp,
            "Team": tm,
            "Pos": pos,
            "Status": status_disp,
            "Team TD Share": f"{td_share:.1f}%",
            "Exp TDs": f"{exp_tds:.2f}",
            "Anytime TD %": td_prob,
            "2+ TDs %": f"{multi_td_prob:.1f}%",
            "Game TD Outlook": verdict
        })

    if not rows:
        return "*No qualifying Anytime TD scorers found for this matchup.*"

    g_df = pd.DataFrame(rows).sort_values("Anytime TD %", ascending=False).head(14)
    g_df["Anytime TD %"] = g_df["Anytime TD %"].map(lambda x: f"**{x:.1f}%**")
    return g_df.to_markdown(index=False)


def format_verdict(stat_name, proj, line, over_pct):
    under_pct = 100.0 - over_pct
    if over_pct >= 60.0:
        return f"✅ **STRONG OVER {line} {stat_name}** ({over_pct:.1f}% hit rate | Proj: {proj:.1f})"
    elif under_pct >= 60.0:
        return f"✅ **STRONG UNDER {line} {stat_name}** ({under_pct:.1f}% hit rate | Proj: {proj:.1f})"
    elif over_pct >= 54.0:
        return f"👍 **Lean Over {line} {stat_name}** ({over_pct:.1f}% | Proj: {proj:.1f})"
    elif under_pct >= 54.0:
        return f"👍 **Lean Under {line} {stat_name}** ({under_pct:.1f}% | Proj: {proj:.1f})"
    else:
        return f"⚖️ **Coin Flip / Pass on {stat_name}** (Line {line} sits right on proj {proj:.1f})"


def make_multi_plot(sim_dict, title):
    plt.close("all")
    fig, axes = plt.subplots(1, len(sim_dict), figsize=(4.2 * len(sim_dict), 3.6))
    if len(sim_dict) == 1:
        axes = [axes]
    for ax, (label, (sims, proj, line)) in zip(axes, sim_dict.items()):
        ax.hist(sims, bins=35, density=True, alpha=0.65, color="#2563eb")
        ax.axvline(proj, color="#16a34a", linestyle="-", linewidth=2, label=f"Proj: {proj:.1f}")
        ax.axvline(line, color="#ef4444", linestyle="--", linewidth=2, label=f"Line: {line}")
        ax.set_title(label, fontsize=10, fontweight="bold")
        ax.legend(fontsize=8)
    plt.suptitle(title, fontsize=12, fontweight="bold")
    plt.tight_layout()
    return fig


def get_matchup_info(player_name, pos, week_num, override_opp=None):
    df = STATE["weekly_df"]
    p_df = df[
        (df["player_display_name"] == player_name) &
        (df["position"] == pos) &
        (df["week"] < int(week_num))
    ].sort_values("week")
    if p_df.empty:
        p_df = df[(df["player_display_name"] == player_name) & (df["position"] == pos)].sort_values("week")

    hist_tm = p_df["team"].iloc[-1] if not p_df.empty else STATE["DEF_TEAMS"][0]
    team = get_current_team(player_name, hist_tm)

    starts_on_curr_tm = len(p_df[p_df["team"] == team]) if not p_df.empty else 0
    is_limited_qb = (pos == "QB" and starts_on_curr_tm < 2)

    opp_map = STATE["week_schedules"].get(int(week_num), {})
    opp, loc = opp_map.get(team, ("BYE WEEK", "vs"))
    if override_opp and override_opp in STATE["DEF_MULTS"].index:
        return p_df, team, override_opp, loc, False, is_limited_qb
    is_bye = opp not in STATE["DEF_MULTS"].index
    return p_df, team, opp, loc, is_bye, is_limited_qb


def build_input_guide(player_name, pos, week_num, override_opp=None):
    if not player_name:
        return STATE["DEF_TEAMS"][0], "Select a player to see matchup input guidance."
    p_df, team, opp, loc, is_bye, is_limited_qb = get_matchup_info(player_name, pos, week_num, override_opp)
    is_out, inj_status = get_injury_status(player_name, week_num)

    inj_banner = f"\n> 🚨 **INJURY ALERT:** {player_name} is listed as **{inj_status}** for Week {week_num}!\n" if is_out else (
        f"\n> ⚠️ **Injury Note:** {player_name} is currently **{inj_status}**.\n" if "Questionable" in inj_status else ""
    )
    qb_sub_banner = f"\n> 🔄 **New Team / Backup QB Model Active:** {player_name} has <2 starts with **{team}** in 2026 — blending his 2026 form with **{team}'s passing system baseline**.\n" if is_limited_qb else ""

    if is_bye:
        return f"{team} — BYE WEEK (No Game)", f"{inj_banner}> ⚠️ **{player_name} ({team})** is on a **BYE** in Week {week_num}. Check **Unlock Opponent** to test a custom matchup."

    mults = STATE["DEF_MULTS"].loc[opp]
    tm_base = STATE["TEAM_QB_BASELINES"].get(team, {"passing_yards": 215.0, "attempts": 32.0, "completions": 20.5, "rushing_yards": 12.0})

    if pos == "QB":
        _, _, _, p_py = simulate_stat(p_df["passing_yards"], mults["passing_yards"], tm_base["passing_yards"], is_limited_qb, n_sims=100)
        _, _, _, p_att = simulate_stat(p_df["attempts"], mults["attempts"], tm_base["attempts"], is_limited_qb, n_sims=100)
        _, _, _, p_cmp = simulate_stat(p_df["completions"], mults["completions"], tm_base["completions"], is_limited_qb, n_sims=100)
        _, _, _, p_ry = simulate_stat(p_df["rushing_yards"], mults["rushing_yards"], tm_base["rushing_yards"], is_limited_qb, n_sims=100)
        guide = (
            f"{inj_banner}{qb_sub_banner}📋 **Live ESPN Input Guide for {player_name} ({team}) {loc} {opp} (Week {week_num}):** "
            f"Enter your sportsbook's posted lines below, or leave blank to auto-test his matchup baseline: "
            f"**Pass Yds:** `{snap_to_half(p_py)}` | **Pass Att:** `{snap_to_half(p_att)}` | "
            f"**Completions:** `{snap_to_half(p_cmp)}` | **Rush Yds:** `{snap_to_half(p_ry)}`"
        )
    elif pos == "RB":
        p_ry = weighted_avg(p_df["rushing_yards"]) * mults["rushing_yards"]
        p_recy = weighted_avg(p_df["receiving_yards"]) * mults["receiving_yards"]
        p_car = weighted_avg(p_df["carries"]) * mults["carries"]
        guide = (
            f"{inj_banner}📋 **Live ESPN Input Guide for {player_name} ({team}) {loc} {opp} (Week {week_num}):** "
            f"Enter your sportsbook's posted lines below, or leave blank to auto-test his matchup baseline: "
            f"**Rush Yds:** `{snap_to_half(p_ry)}` | **Rec Yds:** `{snap_to_half(p_recy)}` | "
            f"**Rush Att:** `{snap_to_half(p_car)}`"
        )
    else:
        p_recy = weighted_avg(p_df["receiving_yards"]) * mults["receiving_yards"]
        p_rec = weighted_avg(p_df["receptions"]) * mults["receptions"]
        guide = (
            f"{inj_banner}📋 **Live ESPN Input Guide for {player_name} ({team}) {loc} {opp} (Week {week_num}):** "
            f"Enter your sportsbook's posted lines below, or leave blank to auto-test his matchup baseline: "
            f"**Rec Yds:** `{snap_to_half(p_recy)}` | **Receptions:** `{snap_to_half(p_rec)}`"
        )
    return opp, guide


# ==========================================
# 4. ANYTIME TD, QB-WR VENUE CORRELATION & 3-TIER PARLAY ENGINE
# ==========================================
def build_anytime_td_board(week_num, game_filter="All Games", hide_injured=True, sort_mode="Anytime TD % (1+)"):
    week_num = int(week_num)
    opp_map = STATE["week_schedules"].get(week_num, {})
    if not opp_map:
        return f"### No scheduled games found for Week {week_num}."

    allowed_teams = set(opp_map.keys())
    if game_filter and game_filter != "All Games" and " @ " in game_filter:
        away_t, home_t = game_filter.split(" @ ")
        allowed_teams = {away_t.strip(), home_t.strip()}

    df = STATE["weekly_df"]
    sub = df[(df["position"].isin(["RB", "WR", "TE", "QB"])) & (df["week"] < week_num)].sort_values("week")
    if sub.empty:
        sub = df[df["position"].isin(["RB", "WR", "TE", "QB"])].sort_values("week")

    rows = []
    for player_name, p_df in sub.groupby("player_display_name"):
        team = get_current_team(player_name, p_df["team"].iloc[-1])
        if team not in allowed_teams or team not in opp_map:
            continue
        pos = p_df["position"].iloc[-1]
        is_out, inj_status = get_injury_status(player_name, week_num)
        if hide_injured and is_out:
            continue

        opp_team, loc = opp_map[team]
        if opp_team not in STATE["DEF_MULTS"].index:
            continue

        td_prob, multi_td_prob, exp_tds, td_share = calc_anytime_td(p_df, team, opp_team)
        if (pos == "QB" and td_prob < 15.0) or td_prob < 8.0:
            continue

        status_badge = "🟢 Active" if not is_out and inj_status == "Healthy" else f"⚠️ {inj_status}"
        if multi_td_prob >= 14.0:
            verdict = "💥 Prime 2+ TD Upside"
        elif td_prob >= 50.0:
            verdict = "🔥 Strong 1+ TD Play"
        elif td_prob >= 38.0:
            verdict = "👍 Solid Value"
        else:
            verdict = "🎯 Longshot"

        rows.append({
            "Player": f"**{player_name}**",
            "Pos": pos,
            "Matchup": f"{team} {loc} {opp_team}",
            "Status": status_badge,
            "Team TD Share": f"{td_share:.1f}%",
            "Expected TDs": f"{exp_tds:.2f}",
            "Anytime TD %": td_prob,
            "2+ TDs %": multi_td_prob,
            "Outlook": verdict
        })

    if not rows:
        return f"### No qualifying Anytime TD projections found for {game_filter} in Week {week_num}."

    sort_col = "2+ TDs %" if "2+" in str(sort_mode) else "Anytime TD %"
    board_df = pd.DataFrame(rows).sort_values(sort_col, ascending=False).head(35)
    board_df["Anytime TD %"] = board_df["Anytime TD %"].map(lambda x: f"**{x:.1f}%**")
    board_df["2+ TDs %"] = board_df["2+ TDs %"].map(lambda x: f"**{x:.1f}%**")

    header = f"### 🔥 Live ESPN 2026 Week {week_num} Anytime & 2+ Touchdown Board — {game_filter}\n"
    header += f"*Sorted by **{sort_col}** using Poisson scoring distributions, player TD share, and opponent defense TDs allowed.*\n\n"
    return header + board_df.to_markdown(index=False)


def _attach_home_away_flag(df):
    """Infers whether each historical row was Home ('vs') or Away ('@') from week_schedules."""
    df = df.copy()
    is_home_list = []
    for _, row in df.iterrows():
        wk = int(row.get("week", 0))
        tm = norm_team(row.get("team", ""))
        sched = STATE["week_schedules"].get(wk, {})
        _, loc = sched.get(tm, ("", "vs"))
        is_home_list.append(loc == "vs")
    df["is_home"] = is_home_list
    return df


def _get_receivers_dropdown_data(qb_name, week_num, hide_injured=True):
    if not qb_name:
        return [], None, "Home (Last 4 Home Games)"
    _, team, opp, loc, is_bye, _ = get_matchup_info(qb_name, "QB", week_num)
    venue_auto = "Home (Last 4 Home Games)" if loc == "vs" else "Away (Last 4 Away Games)"

    df = STATE["weekly_df"]
    sub = df[df["position"].isin(["WR", "TE"])]
    rec_choices = []
    for p_name, p_df in sub.groupby("player_display_name"):
        curr_tm = get_current_team(p_name, p_df["team"].iloc[-1])
        if curr_tm != team:
            continue
        is_out, _ = get_injury_status(p_name, week_num)
        if hide_injured and is_out:
            continue
        pos = p_df["position"].iloc[-1]
        avg_yds = p_df["receiving_yards"].mean()
        rec_choices.append((avg_yds, f"{p_name} ({pos} — {avg_yds:.1f} ypg)", p_name))

    rec_choices.sort(key=lambda x: x[0], reverse=True)
    formatted = [(label, val) for _, label, val in rec_choices]
    default_rec = formatted[0][1] if formatted else None
    return formatted, default_rec, venue_auto


def get_team_receivers_for_qb(qb_name, week_num, hide_injured=True):
    formatted, default_rec, venue_auto = _get_receivers_dropdown_data(qb_name, week_num, hide_injured)
    return gr.Dropdown(choices=formatted, value=default_rec), venue_auto


def run_qb_wr_correlation(qb_name, wr_name, week_num, venue_mode, qb_pass_thresh):
    if not qb_name or not wr_name:
        return "Select both a QB and a WR/TE to analyze venue correlation."

    week_num = int(week_num)
    _, team, opp_team, loc, is_bye, _ = get_matchup_info(qb_name, "QB", week_num)
    sched_venue = "Home" if loc == "vs" else "Away"
    want_home = True if "Home" in str(venue_mode) else False
    venue_label = "Home" if want_home else "Away"

    df = _attach_home_away_flag(STATE["weekly_df"])
    hist = df[df["week"] < week_num].copy()
    if hist.empty:
        hist = df.copy()

    qb_games = hist[(hist["player_display_name"] == qb_name) & (hist["attempts"] > 0)][
        ["week", "team", "opponent_team", "is_home", "passing_yards", "attempts", "completions"]
    ]
    wr_games = hist[hist["player_display_name"] == wr_name][
        ["week", "receiving_yards", "receptions", "receiving_tds"]
    ]

    paired = pd.merge(qb_games, wr_games, on="week", how="inner").sort_values("week", ascending=False)
    venue_df = paired[paired["is_home"] == want_home].head(4)

    if venue_df.empty:
        return f"### ⚠️ No {venue_label} games found where **{qb_name}** and **{wr_name}** played together prior to Week {week_num}."

    high_qb = venue_df[venue_df["passing_yards"] >= float(qb_pass_thresh)]
    corr_r = venue_df["passing_yards"].corr(venue_df["receiving_yards"])
    corr_str = f"{corr_r:+.2f}" if pd.notna(corr_r) else "N/A"

    def_mult = float(STATE["DEF_MULTS"].loc[opp_team]["receiving_yards"]) if opp_team in STATE["DEF_MULTS"].index else 1.0
    def_tag = "Soft Pass Def (+EV)" if def_mult >= 1.08 else ("Tough Pass Def" if def_mult <= 0.92 else "Neutral Pass Def")

    ladders = [10, 20, 30, 40, 50, 60, 75, 90, 100]
    ladder_rows = []
    for yds in ladders:
        base_hits = int((venue_df["receiving_yards"] >= yds).sum())
        base_pct = (base_hits / len(venue_df)) * 100.0

        if len(high_qb) > 0:
            cond_hits = int((high_qb["receiving_yards"] >= yds).sum())
            cond_pct = (cond_hits / len(high_qb)) * 100.0
            cond_disp = f"**{cond_pct:.0f}%** ({cond_hits}/{len(high_qb)})"
        else:
            cond_pct = 0.0
            cond_disp = f"0 games ≥ {int(qb_pass_thresh)}"

        if len(high_qb) > 0 and cond_pct >= 75.0 and yds >= 50:
            signal = "🔥 Prime Correlated Stack (+EV)"
        elif len(high_qb) > 0 and cond_pct >= 50.0 and yds >= 60:
            signal = "🎯 Long Reach Ceiling Play"
        elif base_pct >= 75.0:
            signal = "🛡️ High-Floor Base Leg"
        else:
            signal = "—"

        ladder_rows.append({
            "WR Yardage Ladder": f"**{yds}+ Rec Yds**",
            f"Last {len(venue_df)} {venue_label} Games": f"{base_pct:.0f}% ({base_hits}/{len(venue_df)})",
            f"When {qb_name} ≥ {int(qb_pass_thresh)} Pass Yds": cond_disp,
            "Edge / Signal": signal
        })

    log_rows = []
    for _, r in venue_df.iterrows():
        log_rows.append({
            "Week": f"Wk {int(r['week'])}",
            "Venue": f"{r['team']} {'vs' if r['is_home'] else '@'} {r['opponent_team']}",
            f"{qb_name} Pass Yds": f"**{int(r['passing_yards'])}** ({int(r['completions'])}/{int(r['attempts'])})",
            f"{wr_name} Rec Yds": f"**{int(r['receiving_yards'])}** ({int(r['receptions'])} rec, {int(r['receiving_tds'])} TD)",
            "QB Threshold Hit?": "✅ YES" if r["passing_yards"] >= float(qb_pass_thresh) else "❌ No"
        })

    md = f"""
### 🔗 {qb_name} + {wr_name} — {venue_label} Split Correlation ({team} {loc} {opp_team} | Week {week_num})
* **Week {week_num} Scheduled Venue:** **{sched_venue}** (`{team} {loc} {opp_team}`) | **Opponent Matchup:** `{opp_team}` ({def_mult:.2f}x WR yds allowed — **{def_tag}**)
* **Sample Size:** Last **{len(venue_df)} {venue_label} games** played together | **QB–WR Correlation ($r$):** `{corr_str}`
* **High-Passing Sample:** **{qb_name}** cleared **{int(qb_pass_thresh)}+ Pass Yds** in **{len(high_qb)} of {len(venue_df)}** {venue_label.lower()} games

#### 📊 Conditional Receiving Yardage Ladder (When {qb_name} Hits {int(qb_pass_thresh)}+ Pass Yds)
{pd.DataFrame(ladder_rows).to_markdown(index=False)}

#### 📋 Last {len(venue_df)} {venue_label} Games Boxscore Log
{pd.DataFrame(log_rows).to_markdown(index=False)}
"""
    return md


def _collect_slate_legs(week_num, hide_injured=True):
    """Collects Smart Money, Mid-Tier Correlated/+EV, and Lotto (weak+strong def proven) legs."""
    week_num = int(week_num)
    opp_map = STATE["week_schedules"].get(week_num, {})
    if not opp_map:
        return [], []

    df = STATE["weekly_df"]
    sub = df[(df["position"].isin(["QB", "RB", "WR", "TE"])) & (df["week"] < week_num)].sort_values("week")
    if sub.empty:
        sub = df[df["position"].isin(["QB", "RB", "WR", "TE"])].sort_values("week")

    candidates = []
    team_qbs = {}
    team_wrs = {}

    for player_name, p_df in sub.groupby("player_display_name"):
        if len(p_df) < 2:
            continue
        pos = p_df["position"].iloc[-1]
        team = get_current_team(player_name, p_df["team"].iloc[-1])
        if team not in opp_map:
            continue

        is_out, inj_status = get_injury_status(player_name, week_num)
        if hide_injured and is_out:
            continue
        if is_out:
            continue

        opp_team, loc = opp_map[team]
        if opp_team not in STATE["DEF_MULTS"].index:
            continue

        game_key = f"{team} @ {opp_team}" if loc == "@" else f"{opp_team} @ {team}"
        mults = STATE["DEF_MULTS"].loc[opp_team]
        tm_base = STATE["TEAM_QB_BASELINES"].get(team, {"passing_yards": 215.0, "attempts": 32.0, "completions": 20.5, "rushing_yards": 12.0})
        starts_on_curr_tm = len(p_df[p_df["team"] == team])
        is_limited_qb = (pos == "QB" and starts_on_curr_tm < 2)

        # Check performance against BOTH weak (mult >= 1.05) and strong (mult <= 0.95) defenses
        opp_mult_col = "passing_yards" if pos == "QB" else ("rushing_yards" if pos == "RB" else "receiving_yards")
        stat_col = opp_mult_col
        weak_games, strong_games = 0, 0
        for _, g_row in p_df.iterrows():
            past_opp = norm_team(g_row.get("opponent_team", ""))
            if past_opp in STATE["DEF_MULTS"].index:
                m_val = float(STATE["DEF_MULTS"].loc[past_opp][opp_mult_col])
                val = float(g_row[stat_col])
                if m_val >= 1.05 and val >= (235 if pos == "QB" else 55):
                    weak_games += 1
                if m_val <= 0.95 and val >= (225 if pos == "QB" else 50):
                    strong_games += 1
        proven_all_def = (weak_games >= 1 and strong_games >= 1)

        stat_checks = []
        if pos == "QB":
            s_py, ssn_py, _, proj_py = simulate_stat(p_df["passing_yards"], mults["passing_yards"], tm_base["passing_yards"], is_limited_qb, n_sims=2500)
            s_cmp, ssn_cmp, _, proj_cmp = simulate_stat(p_df["completions"], mults["completions"], tm_base["completions"], is_limited_qb, n_sims=2500)
            stat_checks.append(("Pass Yds", s_py, ssn_py, proj_py, MILESTONES["QB_PY"], float(mults["passing_yards"])))
            stat_checks.append(("Completions", s_cmp, ssn_cmp, proj_cmp, MILESTONES["QB_CMP"], float(mults["completions"])))
            team_qbs[team] = {"player": player_name, "game": game_key, "team": team, "proj_py": proj_py, "s_py": s_py, "mult": float(mults["passing_yards"])}
        elif pos == "RB":
            s_ry, ssn_ry, _, proj_ry = simulate_stat(p_df["rushing_yards"], mults["rushing_yards"], n_sims=2500)
            s_car, ssn_car, _, proj_car = simulate_stat(p_df["carries"], mults["carries"], n_sims=2500)
            stat_checks.append(("Rush Yds", s_ry, ssn_ry, proj_ry, MILESTONES["RB_RY"], float(mults["rushing_yards"])))
            stat_checks.append(("Rush Att", s_car, ssn_car, proj_car, MILESTONES["RB_CAR"], float(mults["carries"])))
        else:
            s_recy, ssn_recy, _, proj_recy = simulate_stat(p_df["receiving_yards"], mults["receiving_yards"], n_sims=2500)
            s_rec, ssn_rec, _, proj_rec = simulate_stat(p_df["receptions"], mults["receptions"], n_sims=2500)
            stat_checks.append(("Rec Yds", s_recy, ssn_recy, proj_recy, MILESTONES["REC_YDS"], float(mults["receiving_yards"])))
            stat_checks.append(("Receptions", s_rec, ssn_rec, proj_rec, MILESTONES["REC_CNT"], float(mults["receptions"])))
            team_wrs.setdefault(team, []).append({"player": player_name, "pos": pos, "game": game_key, "team": team, "proj_recy": proj_recy, "s_recy": s_recy, "mult": float(mults["receiving_yards"])})

        for stat_label, sims, ssn_avg, proj, thresholds, d_mult in stat_checks:
            for t in thresholds:
                hit_pct = float(np.mean(sims >= (t - 0.01))) * 100.0
                ev_edge = ((proj - t) / max(1.0, t)) * 100.0 + ((d_mult - 1.0) * 40.0)
                candidates.append({
                    "game": game_key,
                    "player": player_name,
                    "team": team,
                    "pos": pos,
                    "matchup": f"{team} {loc} {opp_team}",
                    "leg": f"{stat_label} {t}+",
                    "proj": proj,
                    "hit_pct": hit_pct,
                    "ev_edge": ev_edge,
                    "def_mult": d_mult,
                    "proven_all_def": proven_all_def,
                    "inj_note": " (Q)" if "Questionable" in inj_status else ""
                })

        if pos in ["RB", "WR", "TE"]:
            td_prob, multi_td_prob, exp_tds, _ = calc_anytime_td(p_df, team, opp_team)
            if td_prob >= 46.0:
                candidates.append({
                    "game": game_key,
                    "player": player_name,
                    "team": team,
                    "pos": pos,
                    "matchup": f"{team} {loc} {opp_team}",
                    "leg": "Anytime TD (1+)",
                    "proj": exp_tds,
                    "hit_pct": td_prob,
                    "ev_edge": (td_prob - 45.0),
                    "def_mult": float(mults["receiving_yards"]),
                    "proven_all_def": proven_all_def,
                    "inj_note": " (Q)" if "Questionable" in inj_status else ""
                })
            if multi_td_prob >= 14.0:
                candidates.append({
                    "game": game_key,
                    "player": player_name,
                    "team": team,
                    "pos": pos,
                    "matchup": f"{team} {loc} {opp_team}",
                    "leg": "2+ Touchdowns",
                    "proj": exp_tds,
                    "hit_pct": multi_td_prob,
                    "ev_edge": (multi_td_prob - 12.0) * 1.5,
                    "def_mult": float(mults["receiving_yards"]),
                    "proven_all_def": proven_all_def,
                    "inj_note": " (Q)" if "Questionable" in inj_status else ""
                })

    correlated_stacks = []
    for tm, qb_info in team_qbs.items():
        if tm not in team_wrs:
            continue
        top_wr = sorted(team_wrs[tm], key=lambda x: x["proj_recy"], reverse=True)[0]
        qb_t = max([m for m in MILESTONES["QB_PY"] if np.mean(qb_info["s_py"] >= m) >= 0.65] or [175])
        wr_t = max([m for m in MILESTONES["REC_YDS"] if np.mean(top_wr["s_recy"] >= m) >= 0.62] or [25])
        qb_hit = float(np.mean(qb_info["s_py"] >= qb_t)) * 100.0
        wr_hit = float(np.mean(top_wr["s_recy"] >= wr_t)) * 100.0
        joint_corr_prob = min(92.0, (qb_hit / 100.0) * (wr_hit / 100.0) * 1.12 * 100.0)
        correlated_stacks.append({
            "game": qb_info["game"],
            "team": tm,
            "qb_leg": {"game": qb_info["game"], "player": qb_info["player"], "team": tm, "pos": "QB", "leg": f"Pass Yds {qb_t}+", "proj": qb_info["proj_py"], "hit_pct": qb_hit, "ev_edge": (qb_info["mult"] - 1.0) * 100, "inj_note": ""},
            "wr_leg": {"game": top_wr["game"], "player": top_wr["player"], "team": tm, "pos": top_wr["pos"], "leg": f"Rec Yds {wr_t}+", "proj": top_wr["proj_recy"], "hit_pct": wr_hit, "ev_edge": (top_wr["mult"] - 1.0) * 100, "inj_note": ""},
            "joint_prob": joint_corr_prob,
            "def_mult": (qb_info["mult"] + top_wr["mult"]) / 2.0
        })

    return candidates, correlated_stacks


def _format_ticket_table(legs, title, tag_note, corr_boost=1.0):
    if not legs:
        return f"#### {title}\n*Not enough qualifying legs found for this slate.*\n"

    raw_prob = 1.0
    rows = []
    for idx, lg in enumerate(legs, 1):
        raw_prob *= (lg["hit_pct"] / 100.0)
        ev_str = f"+{lg['ev_edge']:.1f}%" if lg.get("ev_edge", 0) > 0 else f"{lg.get('ev_edge', 0):.1f}%"
        rows.append({
            "Leg": f"#{idx}",
            "Game": lg["game"],
            "Player": f"**{lg['player']}{lg.get('inj_note', '')}** ({lg['team']} - {lg['pos']})",
            "Prop / Alt-Line": f"**{lg['leg']}**",
            "Proj": f"{lg['proj']:.1f}" if "TD" not in lg["leg"] else f"{lg['proj']:.2f} TDs",
            "+EV Edge": ev_str,
            "Sim Hit %": f"**{lg['hit_pct']:.1f}%**"
        })

    adj_prob = min(0.95, raw_prob * corr_boost)
    odds_str = ""
    if 0.002 < adj_prob < 0.98:
        dec_odds = 1.0 / adj_prob
        am_odds = int(round((dec_odds - 1) * 100)) if dec_odds >= 2.0 else int(round(-100 / (dec_odds - 1)))
        sign = "+" if am_odds > 0 else ""
        odds_str = f" | Est. Fair Odds: **{sign}{am_odds}**"

    md = f"#### {title}\n*{tag_note} — Combined Hit Rate: **{adj_prob * 100:.1f}%**{odds_str}*\n\n"
    md += pd.DataFrame(rows).to_markdown(index=False) + "\n\n"
    return md


def build_parlay_slips_board(week_num, sgp_game_filter="All Games", hide_injured=True):
    week_num = int(week_num)
    candidates, corr_stacks = _collect_slate_legs(week_num, hide_injured)
    if not candidates:
        return f"### No active player matchups found to build parlay slips for Week {week_num}."

    df_c = pd.DataFrame(candidates)
    if sgp_game_filter and sgp_game_filter != "All Games":
        df_filtered = df_c[df_c["game"] == sgp_game_filter]
        if not df_filtered.empty:
            df_c = df_filtered

    out_md = f"## 🎟️ Week {week_num} Tiered Parlay Slips (Correlated + Plus-EV Engine)\n\n"

    # TIER 1: SMART MONEY SLIPS (3-4 Slips, 3 Legs Each, High Floor, Low Payout)
    out_md += "### 💵 TIER 1: SMART MONEY SLIPS (3–4 Reliable 3-Leg Base Builders)\n"
    smart_pool = df_c[(df_c["hit_pct"] >= 76.0) & (df_c["ev_edge"] >= 0.0)].sort_values(["hit_pct", "ev_edge"], ascending=False)
    used_players_smart = set()
    smart_slips_built = 0

    for slip_idx in range(1, 5):
        slip_legs = []
        used_games_this_slip = set()
        for _, r in smart_pool.iterrows():
            if r["player"] in used_players_smart:
                continue
            if sgp_game_filter == "All Games" and r["game"] in used_games_this_slip:
                continue
            slip_legs.append(r.to_dict())
            used_players_smart.add(r["player"])
            used_games_this_slip.add(r["game"])
            if len(slip_legs) == 3:
                break
        if len(slip_legs) == 3:
            smart_slips_built += 1
            out_md += _format_ticket_table(
                slip_legs,
                f"🛡️ Smart Money Slip #{slip_idx} (3-Leg High-Floor)",
                "76%+ individual sim hit probability + positive matchup edge"
            )
    if smart_slips_built == 0:
        out_md += "*Not enough 76%+ floor legs on this filter to build 3-leg Smart Money slips.*\n\n"

    out_md += "---\n"

    # TIER 2: MID TIER PARLAYS (Correlation + Calculated +EV Risks)
    out_md += "### ⚡ TIER 2: MID TIER PARLAYS (QB–WR Correlation + Calculated +EV Risks)\n"
    stacks_sorted = sorted(corr_stacks, key=lambda x: x["def_mult"], reverse=True)
    if sgp_game_filter and sgp_game_filter != "All Games":
        stacks_sorted = [s for s in stacks_sorted if s["game"] == sgp_game_filter]

    mid_plus_ev_pool = df_c[(df_c["hit_pct"] >= 54.0) & (df_c["hit_pct"] <= 74.0) & (df_c["ev_edge"] >= 5.0)].sort_values("ev_edge", ascending=False)

    mid_built = 0
    for m_idx, st in enumerate(stacks_sorted[:2], 1):
        mid_legs = [st["qb_leg"], st["wr_leg"]]
        used_p = {st["qb_leg"]["player"], st["wr_leg"]["player"]}
        for _, r in mid_plus_ev_pool.iterrows():
            if r["player"] in used_p:
                continue
            if sgp_game_filter == "All Games" and r["game"] == st["game"]:
                continue
            mid_legs.append(r.to_dict())
            used_p.add(r["player"])
            if len(mid_legs) == 4:
                break
        if len(mid_legs) >= 3:
            mid_built += 1
            out_md += _format_ticket_table(
                mid_legs,
                f"🔗 Mid-Tier Correlated Stack #{m_idx} ({st['team']} QB+WR + +EV Legs)",
                "Positive QB–WR yardage correlation paired with +EV matchup edges",
                corr_boost=1.12
            )
    if mid_built == 0:
        out_md += "*No qualifying correlated QB–WR stacks found for this filter.*\n\n"

    out_md += "---\n"

    # TIER 3: LOTTO TIER PARLAY (Crazy Money — Defense-Proof Ceiling Reach)
    out_md += "### 🚀 TIER 3: LOTTO TIER PARLAYS (High-Variance Ceiling Reach — Weak & Strong Defense Proven)\n"
    lotto_pool = df_c[(df_c["hit_pct"] >= 18.0) & (df_c["hit_pct"] <= 40.0)].sort_values(
        ["proven_all_def", "ev_edge", "hit_pct"], ascending=[False, False, False]
    )

    used_players_lotto = set()
    for l_idx in range(1, 3):
        lotto_legs = []
        used_games_lotto = set()
        for _, r in lotto_pool.iterrows():
            if r["player"] in used_players_lotto:
                continue
            if sgp_game_filter == "All Games" and r["game"] in used_games_lotto:
                continue
            leg_dict = r.to_dict()
            if leg_dict.get("proven_all_def"):
                leg_dict["leg"] = f"{leg_dict['leg']} [All-Def Proven]"
            lotto_legs.append(leg_dict)
            used_players_lotto.add(r["player"])
            used_games_lotto.add(r["game"])
            if len(lotto_legs) == 4:
                break
        if len(lotto_legs) >= 3:
            out_md += _format_ticket_table(
                lotto_legs,
                f"🎰 Lotto Tier Ticket #{l_idx} (4-Leg Ceiling Longshot)",
                "Targets players who spike against both weak & strong defenses (18%–40% reach legs)"
            )

    return out_md


# ==========================================
# 5. POSITION SIMULATION RUNNERS
# ==========================================
def run_qb_sim(player_name, week_num, opp_val, unlock_opp, txt_py, txt_att, txt_cmp, txt_ry):
    is_out, inj_status = get_injury_status(player_name, week_num)
    override = opp_val if unlock_opp else None
    p_df, team, opp_team, loc, is_bye, is_limited_qb = get_matchup_info(player_name, "QB", week_num, override)
    if is_bye:
        return f"### ⚠️ {player_name} ({team}) is on a BYE in Week {week_num}. Check 'Unlock Opponent' to simulate a hypothetical matchup.", None

    mults = STATE["DEF_MULTS"].loc[opp_team]
    avgs = STATE["DEF_AVGS"].loc[opp_team]
    tm_base = STATE["TEAM_QB_BASELINES"].get(team, {"passing_yards": 215.0, "attempts": 32.0, "completions": 20.5, "rushing_yards": 12.0})

    s_py, ssn_py, w_py, proj_py = simulate_stat(p_df["passing_yards"], mults["passing_yards"], tm_base["passing_yards"], is_limited_qb)
    s_att, ssn_att, w_att, proj_att = simulate_stat(p_df["attempts"], mults["attempts"], tm_base["attempts"], is_limited_qb)
    s_cmp, ssn_cmp, w_cmp, proj_cmp = simulate_stat(p_df["completions"], mults["completions"], tm_base["completions"], is_limited_qb)
    s_ry, ssn_ry, w_ry, proj_ry = simulate_stat(p_df["rushing_yards"], mults["rushing_yards"], tm_base["rushing_yards"], is_limited_qb)
    td_prob, multi_td_prob, exp_tds, td_share = calc_anytime_td(p_df, team, opp_team)

    l_py, l_att, l_cmp, l_ry = parse_line(txt_py, proj_py), parse_line(txt_att, proj_att), parse_line(txt_cmp, proj_cmp), parse_line(txt_ry, proj_ry)
    o_py, o_att, o_cmp, o_ry = np.mean(s_py > l_py)*100, np.mean(s_att > l_att)*100, np.mean(s_cmp > l_cmp)*100, np.mean(s_ry > l_ry)*100

    inj_warn = f"\n> 🚨 **WARNING: {player_name} is marked {inj_status} for Week {week_num}!** Do not play props unless cleared.\n" if is_out else ""
    sub_note = f"\n> 🔄 **New Team / Backup Starter Adjustment:** Blended {team}'s 2026 passing system baseline with {player_name}'s 2026 stats (<2 starts with {team}).\n" if is_limited_qb else ""
    base_label = "Team-System Blend" if is_limited_qb else "L5 Weighted"

    milestone_md = build_milestone_table([
        ("Pass YDS", s_py, MILESTONES["QB_PY"]),
        ("Pass Att", s_att, MILESTONES["QB_ATT"]),
        ("Completions", s_cmp, MILESTONES["QB_CMP"]),
        ("Rush YDS", s_ry, MILESTONES["QB_RY"]),
    ])
    game_td_md = build_game_td_matchup_table(team, opp_team, week_num, highlight_player=player_name)

    md = f"""
### {player_name} ({team}) {loc} {opp_team} — Live ESPN 2026 Week {week_num} Simulation (10,000 Runs)
{inj_warn}{sub_note}**{opp_team} 2026 Defense Allowed/Game:** {avgs['passing_yards']:.1f} Pass Yds | {avgs['completions']:.1f}/{avgs['attempts']:.1f} Cmp/Att | {avgs['rushing_yards']:.1f} Rush Yds

#### 🎯 Careful Prediction Summary
* {format_verdict("Passing Yards", proj_py, l_py, o_py)}
* {format_verdict("Pass Attempts", proj_att, l_att, o_att)}
* {format_verdict("Completions", proj_cmp, l_cmp, o_cmp)}
* {format_verdict("Rushing Yards", proj_ry, l_ry, o_ry)}
* 🏈 **{player_name} Anytime TD %:** **{td_prob:.1f}%** | **2+ TDs %:** **{multi_td_prob:.1f}%** ({exp_tds:.2f} Exp TDs | {td_share:.1f}% team TD share)

| Stat Category | 2026 Avg | {base_label} | Matchup Proj | Line Used | Over % | Under % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Passing Yards** | {ssn_py:.1f} | {w_py:.1f} | **{proj_py:.1f}** | {l_py} | **{o_py:.1f}%** | {100-o_py:.1f}% |
| **Pass Attempts** | {ssn_att:.1f} | {w_att:.1f} | **{proj_att:.1f}** | {l_att} | **{o_att:.1f}%** | {100-o_att:.1f}% |
| **Completions** | {ssn_cmp:.1f} | {w_cmp:.1f} | **{proj_cmp:.1f}** | {l_cmp} | **{o_cmp:.1f}%** | {100-o_cmp:.1f}% |
| **Rushing Yards** | {ssn_ry:.1f} | {w_ry:.1f} | **{proj_ry:.1f}** | {l_ry} | **{o_ry:.1f}%** | {100-o_ry:.1f}% |

#### 📊 {player_name} Milestone & Alt-Line Ladder (Pass YDS 175+, Att, Cmp, Rush YDS)
{milestone_md}

#### 🔥 Full-Game Anytime & 2+ TD Predictor ({team} {loc} {opp_team} — Both Teams)
{game_td_md}
"""
    fig = make_multi_plot({
        "Pass Yards": (s_py, proj_py, l_py), "Attempts": (s_att, proj_att, l_att),
        "Completions": (s_cmp, proj_cmp, l_cmp), "Rush Yards": (s_ry, proj_ry, l_ry),
    }, f"{player_name} ({team}) vs {opp_team} (2026 Week {week_num})")
    return md, fig


def run_rb_sim(player_name, week_num, opp_val, unlock_opp, txt_ry, txt_recy, txt_car):
    is_out, inj_status = get_injury_status(player_name, week_num)
    override = opp_val if unlock_opp else None
    p_df, team, opp_team, loc, is_bye, _ = get_matchup_info(player_name, "RB", week_num, override)
    if is_bye:
        return f"### ⚠️ {player_name} ({team}) is on a BYE in Week {week_num}. Check 'Unlock Opponent' to simulate a hypothetical matchup.", None

    mults = STATE["DEF_MULTS"].loc[opp_team]
    avgs = STATE["DEF_AVGS"].loc[opp_team]

    s_ry, ssn_ry, w_ry, proj_ry = simulate_stat(p_df["rushing_yards"], mults["rushing_yards"])
    s_recy, ssn_recy, w_recy, proj_recy = simulate_stat(p_df["receiving_yards"], mults["receiving_yards"])
    s_car, ssn_car, w_car, proj_car = simulate_stat(p_df["carries"], mults["carries"])
    td_prob, multi_td_prob, exp_tds, td_share = calc_anytime_td(p_df, team, opp_team)

    l_ry, l_recy, l_car = parse_line(txt_ry, proj_ry), parse_line(txt_recy, proj_recy), parse_line(txt_car, proj_car)
    o_ry, o_recy, o_car = np.mean(s_ry > l_ry)*100, np.mean(s_recy > l_recy)*100, np.mean(s_car > l_car)*100

    td_note = f"🔥 **Strong Anytime TD Look** ({td_prob:.1f}% 1+ TD | {multi_td_prob:.1f}% 2+ TDs | {td_share:.1f}% team TD share)" if td_prob >= 48.0 else f"⚠️ **TD-Dependent / Caution** ({td_prob:.1f}% 1+ TD | {multi_td_prob:.1f}% 2+ TDs)"
    inj_warn = f"\n> 🚨 **WARNING: {player_name} is marked {inj_status} for Week {week_num}!** Do not play props unless cleared.\n" if is_out else ""

    milestone_md = build_milestone_table([
        ("Rush YDS", s_ry, MILESTONES["RB_RY"]),
        ("Rush Att", s_car, MILESTONES["RB_CAR"]),
        ("Rec YDS", s_recy, MILESTONES["RB_RECY"]),
    ])
    game_td_md = build_game_td_matchup_table(team, opp_team, week_num, highlight_player=player_name)

    md = f"""
### {player_name} ({team}) {loc} {opp_team} — Live ESPN 2026 Week {week_num} Simulation (10,000 Runs)
{inj_warn}**{opp_team} 2026 Defense Allowed/Game:** {avgs['rushing_yards']:.1f} Rush Yds | {avgs['carries']:.1f} Carries | {avgs['receiving_yards']:.1f} Rec Yds | {STATE['DEF_ALLOWED_TDS'].get(opp_team, 2.5):.2f} TDs

#### 🎯 Careful Prediction Summary
* {format_verdict("Rushing Yards", proj_ry, l_ry, o_ry)}
* {format_verdict("Receiving Yards", proj_recy, l_recy, o_recy)}
* {format_verdict("Rush Attempts", proj_car, l_car, o_car)}
* {td_note}

| Stat Category | 2026 Avg | L5 Weighted | Matchup Proj | Line Used | Over % | Under % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rushing Yards** | {ssn_ry:.1f} | {w_ry:.1f} | **{proj_ry:.1f}** | {l_ry} | **{o_ry:.1f}%** | {100-o_ry:.1f}% |
| **Receiving Yards** | {ssn_recy:.1f} | {w_recy:.1f} | **{proj_recy:.1f}** | {l_recy} | **{o_recy:.1f}%** | {100-o_recy:.1f}% |
| **Rush Attempts** | {ssn_car:.1f} | {w_car:.1f} | **{proj_car:.1f}** | {l_car} | **{o_car:.1f}%** | {100-o_car:.1f}% |
| **Anytime TD (1+)** | — | {td_share:.1f}% Share | **{exp_tds:.2f} Exp TDs** | Yes (0.5) | **{td_prob:.1f}%** | {100-td_prob:.1f}% |
| **2+ Touchdowns** | — | {td_share:.1f}% Share | **{exp_tds:.2f} Exp TDs** | Yes (1.5) | **{multi_td_prob:.1f}%** | {100-multi_td_prob:.1f}% |

#### 📊 {player_name} Milestone & Alt-Line Ladder (Rush YDS 30+, Rush Att 3+, Rec YDS)
{milestone_md}

#### 🔥 Full-Game Anytime & 2+ TD Predictor ({team} {loc} {opp_team} — Both Teams)
{game_td_md}
"""
    fig = make_multi_plot({
        "Rush Yards": (s_ry, proj_ry, l_ry), "Rec Yards": (s_recy, proj_recy, l_recy), "Rush Attempts": (s_car, proj_car, l_car),
    }, f"{player_name} ({team}) vs {opp_team} (2026 Week {week_num})")
    return md, fig


def run_pass_catcher_sim(player_name, pos, week_num, opp_val, unlock_opp, txt_recy, txt_rec):
    is_out, inj_status = get_injury_status(player_name, week_num)
    override = opp_val if unlock_opp else None
    p_df, team, opp_team, loc, is_bye, _ = get_matchup_info(player_name, pos, week_num, override)
    if is_bye:
        return f"### ⚠️ {player_name} ({team}) is on a BYE in Week {week_num}. Check 'Unlock Opponent' to simulate a hypothetical matchup.", None

    mults = STATE["DEF_MULTS"].loc[opp_team]
    avgs = STATE["DEF_AVGS"].loc[opp_team]

    s_recy, ssn_recy, w_recy, proj_recy = simulate_stat(p_df["receiving_yards"], mults["receiving_yards"])
    s_rec, ssn_rec, w_rec, proj_rec = simulate_stat(p_df["receptions"], mults["receptions"])
    td_prob, multi_td_prob, exp_tds, td_share = calc_anytime_td(p_df, team, opp_team)

    l_recy, l_rec = parse_line(txt_recy, proj_recy), parse_line(txt_rec, proj_rec)
    o_recy, o_rec = np.mean(s_recy > l_recy)*100, np.mean(s_rec > l_rec)*100

    td_note = f"🔥 **Strong Anytime TD Look** ({td_prob:.1f}% 1+ TD | {multi_td_prob:.1f}% 2+ TDs | {td_share:.1f}% team TD share)" if td_prob >= 45.0 else f"⚠️ **TD-Dependent / Caution** ({td_prob:.1f}% 1+ TD | {multi_td_prob:.1f}% 2+ TDs)"
    inj_warn = f"\n> 🚨 **WARNING: {player_name} is marked {inj_status} for Week {week_num}!** Do not play props unless cleared.\n" if is_out else ""

    milestone_md = build_milestone_table([
        ("Rec", s_rec, MILESTONES["REC_CNT"]),
        ("Rec YDS", s_recy, MILESTONES["REC_YDS"]),
    ])
    game_td_md = build_game_td_matchup_table(team, opp_team, week_num, highlight_player=player_name)

    md = f"""
### {player_name} ({team} - {pos}) {loc} {opp_team} — Live ESPN 2026 Week {week_num} Simulation (10,000 Runs)
{inj_warn}**{opp_team} 2026 Defense Allowed/Game:** {avgs['receiving_yards']:.1f} Rec Yds | {avgs['receptions']:.1f} Receptions | {STATE['DEF_ALLOWED_TDS'].get(opp_team, 2.5):.2f} TDs

#### 🎯 Careful Prediction Summary
* {format_verdict("Receiving Yards", proj_recy, l_recy, o_recy)}
* {format_verdict("Receptions", proj_rec, l_rec, o_rec)}
* {td_note}

| Stat Category | 2026 Avg | L5 Weighted | Matchup Proj | Line Used | Over % | Under % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Receiving Yards** | {ssn_recy:.1f} | {w_recy:.1f} | **{proj_recy:.1f}** | {l_recy} | **{o_recy:.1f}%** | {100-o_recy:.1f}% |
| **Receptions** | {ssn_rec:.1f} | {w_rec:.1f} | **{proj_rec:.1f}** | {l_rec} | **{o_rec:.1f}%** | {100-o_rec:.1f}% |
| **Anytime TD (1+)** | — | {td_share:.1f}% Share | **{exp_tds:.2f} Exp TDs** | Yes (0.5) | **{td_prob:.1f}%** | {100-td_prob:.1f}% |
| **2+ Touchdowns** | — | {td_share:.1f}% Share | **{exp_tds:.2f} Exp TDs** | Yes (1.5) | **{multi_td_prob:.1f}%** | {100-multi_td_prob:.1f}% |

#### 📊 {player_name} ({pos}) Milestone & Alt-Line Ladder (Rec 2+, Rec YDS 25+)
{milestone_md}

#### 🔥 Full-Game Anytime & 2+ TD Predictor ({team} {loc} {opp_team} — Both Teams)
{game_td_md}
"""
    fig = make_multi_plot({
        "Receiving Yards": (s_recy, proj_recy, l_recy), "Receptions": (s_rec, proj_rec, l_rec),
    }, f"{player_name} ({team}) vs {opp_team} (2026 Week {week_num})")
    return md, fig


def refresh_all_rosters(week_num, hide_injured, td_sort_mode="Anytime TD % (1+)"):
    qbs = get_players_by_pos("QB", week_num, hide_injured)
    rbs = get_players_by_pos("RB", week_num, hide_injured)
    wrs = get_players_by_pos("WR", week_num, hide_injured)
    tes = get_players_by_pos("TE", week_num, hide_injured)

    qb_val = qbs[0][1] if qbs else None
    rb_val = rbs[0][1] if rbs else None
    wr_val = wrs[0][1] if wrs else None
    te_val = tes[0][1] if tes else None

    qb_opp, qb_g = build_input_guide(qb_val, "QB", week_num)
    rb_opp, rb_g = build_input_guide(rb_val, "RB", week_num)
    wr_opp, wr_g = build_input_guide(wr_val, "WR", week_num)
    te_opp, te_g = build_input_guide(te_val, "TE", week_num)

    rec_choices, rec_val, venue_auto = _get_receivers_dropdown_data(qb_val, week_num, hide_injured)
    corr_init_md = run_qb_wr_correlation(qb_val, rec_val, week_num, venue_auto, 250)

    game_labels = STATE["week_game_lists"].get(int(week_num), ["All Games"])
    td_board_md = build_anytime_td_board(week_num, "All Games", hide_injured, td_sort_mode)
    parlay_slips_md = build_parlay_slips_board(week_num, "All Games", hide_injured)

    return (
        gr.Dropdown(choices=qbs, value=qb_val), qb_opp, qb_g,
        gr.Dropdown(choices=rbs, value=rb_val), rb_opp, rb_g,
        gr.Dropdown(choices=wrs, value=wr_val), wr_opp, wr_g,
        gr.Dropdown(choices=tes, value=te_val), te_opp, te_g,
        gr.Dropdown(choices=game_labels, value="All Games"), td_board_md,
        gr.Dropdown(choices=game_labels, value="All Games"), parlay_slips_md,
        gr.Dropdown(choices=qbs, value=qb_val), gr.Dropdown(choices=rec_choices, value=rec_val), venue_auto, corr_init_md
    )


def sync_live_espn_now(week_num, hide_injured, td_sort_mode):
    global STATE
    STATE = load_all_live_data()
    return refresh_all_rosters(week_num, hide_injured, td_sort_mode)


def toggle_opp_lock(unlock):
    return gr.Dropdown(interactive=unlock)


# ==========================================
# 6. GRADIO UI LAYOUT (NFL_PREDI)
# ==========================================
QB_CHOICES = get_players_by_pos("QB", DEFAULT_WEEK, True)
RB_CHOICES = get_players_by_pos("RB", DEFAULT_WEEK, True)
WR_CHOICES = get_players_by_pos("WR", DEFAULT_WEEK, True)
TE_CHOICES = get_players_by_pos("TE", DEFAULT_WEEK, True)
INIT_GAMES = STATE["week_game_lists"].get(DEFAULT_WEEK, ["All Games"])

init_qb_val = QB_CHOICES[0][1] if QB_CHOICES else None
init_rb_val = RB_CHOICES[0][1] if RB_CHOICES else None
init_wr_val = WR_CHOICES[0][1] if WR_CHOICES else None
init_te_val = TE_CHOICES[0][1] if TE_CHOICES else None

init_qb_opp, init_qb_guide = build_input_guide(init_qb_val, "QB", DEFAULT_WEEK)
init_rb_opp, init_rb_guide = build_input_guide(init_rb_val, "RB", DEFAULT_WEEK)
init_wr_opp, init_wr_guide = build_input_guide(init_wr_val, "WR", DEFAULT_WEEK)
init_te_opp, init_te_guide = build_input_guide(init_te_val, "TE", DEFAULT_WEEK)
init_td_board = build_anytime_td_board(DEFAULT_WEEK, "All Games", True, "Anytime TD % (1+)")
init_parlay_slips = build_parlay_slips_board(DEFAULT_WEEK, "All Games", True)

init_corr_rec_choices, init_corr_rec_val, init_corr_venue = _get_receivers_dropdown_data(init_qb_val, DEFAULT_WEEK, True)
init_corr_md = run_qb_wr_correlation(init_qb_val, init_corr_rec_val, DEFAULT_WEEK, init_corr_venue, 250)

with gr.Blocks(theme=gr.themes.Soft(), title="NFL_PREDI") as demo:
    with gr.Row():
        gr.Markdown("# 🏈 NFL_PREDI — Live ESPN 2026–27 Player Prop & Parlay Simulator")
        week_selector = gr.Dropdown(choices=AVAILABLE_WEEKS, value=DEFAULT_WEEK, label="Active NFL Week (ESPN Live)", scale=1)
        hide_inj_chk = gr.Checkbox(label="Hide Injured / Out Players (ESPN Live + Full IR)", value=True)
        sync_btn = gr.Button("🔄 Sync Live ESPN Stats", variant="secondary", scale=1)

    with gr.Tabs():
        # --- 3-TIER PARLAY TICKET SLIPS TAB ---
        with gr.Tab("🎟️ Parlay Ticket Slips"):
            with gr.Row():
                sgp_game_filter = gr.Dropdown(
                    choices=INIT_GAMES,
                    value="All Games",
                    label="Filter Matchup (All Games = Full Slate Smart Money, Mid-Tier Correlated & Lotto Slips)"
                )
                regen_slips_btn = gr.Button("🎲 Regenerate / Refresh Ticket Slips", variant="primary")
            parlay_slips_out = gr.Markdown(init_parlay_slips)
            sgp_game_filter.change(build_parlay_slips_board, [week_selector, sgp_game_filter, hide_inj_chk], parlay_slips_out)
            regen_slips_btn.click(build_parlay_slips_board, [week_selector, sgp_game_filter, hide_inj_chk], parlay_slips_out)

        # --- QB-WR VENUE CORRELATION TAB ---
        with gr.Tab("🔗 QB-WR Venue Correlation"):
            gr.Markdown("### Last 4 Home / Away Games Split & Conditional Receiving Yardage Ladder")
            with gr.Row():
                corr_qb = gr.Dropdown(QB_CHOICES, label="Select QB", value=init_qb_val)
                corr_wr = gr.Dropdown(choices=init_corr_rec_choices, value=init_corr_rec_val, label="Select Key WR / TE (Same Team)", interactive=True)
                corr_venue = gr.Radio(
                    choices=["Home (Last 4 Home Games)", "Away (Last 4 Away Games)"],
                    value=init_corr_venue,
                    label="Game Location Split (Auto-Detects Week Schedule)"
                )
            with gr.Row():
                corr_qb_thresh = gr.Slider(
                    minimum=175, maximum=375, step=25, value=250,
                    label="If QB Throws For At Least (Passing Yards):"
                )
                corr_btn = gr.Button("Analyze QB–WR Venue Correlation", variant="primary")
            corr_out_md = gr.Markdown(init_corr_md)

            corr_qb.change(
                fn=get_team_receivers_for_qb,
                inputs=[corr_qb, week_selector, hide_inj_chk],
                outputs=[corr_wr, corr_venue]
            )
            corr_btn.click(
                fn=run_qb_wr_correlation,
                inputs=[corr_qb, corr_wr, week_selector, corr_venue, corr_qb_thresh],
                outputs=corr_out_md
            )

        # --- ANYTIME & 2+ TD BOARD TAB ---
        with gr.Tab("🔥 Anytime & 2+ TD % Board"):
            with gr.Row():
                td_game_filter = gr.Dropdown(choices=INIT_GAMES, value="All Games", label="Filter by Game Matchup (Selected Week)")
                td_sort_radio = gr.Radio(
                    choices=["Anytime TD % (1+)", "2+ TDs % (Multi-TD)"],
                    value="Anytime TD % (1+)",
                    label="Rank Board By"
                )
            td_board_out = gr.Markdown(init_td_board)
            td_game_filter.change(build_anytime_td_board, [week_selector, td_game_filter, hide_inj_chk, td_sort_radio], td_board_out)
            td_sort_radio.change(build_anytime_td_board, [week_selector, td_game_filter, hide_inj_chk, td_sort_radio], td_board_out)

        # --- QB TAB ---
        with gr.Tab("NFL: QB"):
            with gr.Row():
                qb_p = gr.Dropdown(QB_CHOICES, label="Select QB (Live ESPN Roster & Depth Chart)", value=init_qb_val)
                qb_opp = gr.Dropdown(STATE["DEF_TEAMS"], label="Scheduled Opponent Defense (Locked)", value=init_qb_opp, interactive=False, allow_custom_value=True)
                qb_unlock = gr.Checkbox(label="Unlock Opponent", value=False)
            qb_guide_md = gr.Markdown(init_qb_guide)
            with gr.Row():
                qb_t_py = gr.Textbox(label="Pass Yds Line", placeholder="Type Pass Yds line or leave blank")
                qb_t_att = gr.Textbox(label="Pass Att Line", placeholder="Type Pass Att line or leave blank")
                qb_t_cmp = gr.Textbox(label="Completions Line", placeholder="Type Completions line or leave blank")
                qb_t_ry = gr.Textbox(label="Rush Yds Line", placeholder="Type Rush Yds line or leave blank")
            qb_btn = gr.Button("Simulate QB Matchup", variant="primary")
            qb_out_md = gr.Markdown()
            qb_out_plt = gr.Plot()

            qb_p.change(lambda p, w: build_input_guide(p, "QB", w), [qb_p, week_selector], [qb_opp, qb_guide_md])
            qb_unlock.change(toggle_opp_lock, qb_unlock, qb_opp)
            qb_btn.click(run_qb_sim, [qb_p, week_selector, qb_opp, qb_unlock, qb_t_py, qb_t_att, qb_t_cmp, qb_t_ry], [qb_out_md, qb_out_plt])

        # --- RB TAB ---
        with gr.Tab("NFL: RB"):
            with gr.Row():
                rb_p = gr.Dropdown(RB_CHOICES, label="Select RB (Player & Team)", value=init_rb_val)
                rb_opp = gr.Dropdown(STATE["DEF_TEAMS"], label="Scheduled Opponent Defense (Locked)", value=init_rb_opp, interactive=False, allow_custom_value=True)
                rb_unlock = gr.Checkbox(label="Unlock Opponent", value=False)
            rb_guide_md = gr.Markdown(init_rb_guide)
            with gr.Row():
                rb_t_ry = gr.Textbox(label="Rush Yds Line", placeholder="Type Rush Yds line or leave blank")
                rb_t_recy = gr.Textbox(label="Rec Yds Line", placeholder="Type Rec Yds line or leave blank")
                rb_t_car = gr.Textbox(label="Rush Att Line", placeholder="Type Rush Att line or leave blank")
            rb_btn = gr.Button("Simulate RB Matchup", variant="primary")
            rb_out_md = gr.Markdown()
            rb_out_plt = gr.Plot()

            rb_p.change(lambda p, w: build_input_guide(p, "RB", w), [rb_p, week_selector], [rb_opp, rb_guide_md])
            rb_unlock.change(toggle_opp_lock, rb_unlock, rb_opp)
            rb_btn.click(run_rb_sim, [rb_p, week_selector, rb_opp, rb_unlock, rb_t_ry, rb_t_recy, rb_t_car], [rb_out_md, rb_out_plt])

        # --- WR TAB ---
        with gr.Tab("NFL: WR"):
            with gr.Row():
                wr_p = gr.Dropdown(WR_CHOICES, label="Select WR (Player & Team)", value=init_wr_val)
                wr_opp = gr.Dropdown(STATE["DEF_TEAMS"], label="Scheduled Opponent Defense (Locked)", value=init_wr_opp, interactive=False, allow_custom_value=True)
                wr_unlock = gr.Checkbox(label="Unlock Opponent", value=False)
            wr_guide_md = gr.Markdown(init_wr_guide)
            with gr.Row():
                wr_t_recy = gr.Textbox(label="Rec Yds Line", placeholder="Type Rec Yds line or leave blank")
                wr_t_rec = gr.Textbox(label="Receptions Line", placeholder="Type Receptions line or leave blank")
            wr_btn = gr.Button("Simulate WR Matchup", variant="primary")
            wr_out_md = gr.Markdown()
            wr_out_plt = gr.Plot()

            wr_p.change(lambda p, w: build_input_guide(p, "WR", w), [wr_p, week_selector], [wr_opp, wr_guide_md])
            wr_unlock.change(toggle_opp_lock, wr_unlock, wr_opp)
            wr_btn.click(lambda p, w, o, u, y, r: run_pass_catcher_sim(p, "WR", w, o, u, y, r), [wr_p, week_selector, wr_opp, wr_unlock, wr_t_recy, wr_t_rec], [wr_out_md, wr_out_plt])

        # --- TE TAB ---
        with gr.Tab("NFL: TE"):
            with gr.Row():
                te_p = gr.Dropdown(TE_CHOICES, label="Select TE (Player & Team)", value=init_te_val)
                te_opp = gr.Dropdown(STATE["DEF_TEAMS"], label="Scheduled Opponent Defense (Locked)", value=init_te_opp, interactive=False, allow_custom_value=True)
                te_unlock = gr.Checkbox(label="Unlock Opponent", value=False)
            te_guide_md = gr.Markdown(init_te_guide)
            with gr.Row():
                te_t_recy = gr.Textbox(label="Rec Yds Line", placeholder="Type Rec Yds line or leave blank")
                te_t_rec = gr.Textbox(label="Receptions Line", placeholder="Type Receptions line or leave blank")
            te_btn = gr.Button("Simulate TE Matchup", variant="primary")
            te_out_md = gr.Markdown()
            te_out_plt = gr.Plot()

            te_p.change(lambda p, w: build_input_guide(p, "TE", w), [te_p, week_selector], [te_opp, te_guide_md])
            te_unlock.change(toggle_opp_lock, te_unlock, te_opp)
            te_btn.click(lambda p, w, o, u, y, r: run_pass_catcher_sim(p, "TE", w, o, u, y, r), [te_p, week_selector, te_opp, te_unlock, te_t_recy, te_t_rec], [te_out_md, te_out_plt])

    all_roster_outputs = [
        qb_p, qb_opp, qb_guide_md,
        rb_p, rb_opp, rb_guide_md,
        wr_p, wr_opp, wr_guide_md,
        te_p, te_opp, te_guide_md,
        td_game_filter, td_board_out,
        sgp_game_filter, parlay_slips_out,
        corr_qb, corr_wr, corr_venue, corr_out_md
    ]
    week_selector.change(refresh_all_rosters, [week_selector, hide_inj_chk, td_sort_radio], all_roster_outputs)
    hide_inj_chk.change(refresh_all_rosters, [week_selector, hide_inj_chk, td_sort_radio], all_roster_outputs)
    sync_btn.click(sync_live_espn_now, [week_selector, hide_inj_chk, td_sort_radio], all_roster_outputs)

if __name__ == "__main__":
    if os.name == "nt":
        def open_app_window():
            time.sleep(1.5)
            subprocess.Popen(["cmd", "/c", "start", "msedge", "--app=http://127.0.0.1:10000"])

        threading.Thread(target=open_app_window, daemon=True).start()

    port = int(os.environ.get("PORT", 10000))
    demo.launch(server_name="0.0.0.0", server_port=port)