
import { useEffect, useState } from "react";
import api from "../api/axios";

import { useNavigate } from "react-router-dom";

const list = data => Array.isArray(data) ? data : data?.results || [];
const message = error => {
  const data = error.response?.data;
  return typeof data === "string" ? data : data ? JSON.stringify(data) : "Could not connect to the server.";
};

const initialForm = {
  first_name: "", middle_name: "", last_name: "", preferred_name: "",
  gender: "M", date_of_birth: "", nationality: "", preferred_foot: "RIGHT",
  jersey_name: "", current_height_cm: "", current_weight_kg: "",
  organization: "", team: "", season: "", position: "",
  squad_number: "", registration_type: "ACADEMY", start_date: "", photo: null
};

export default function Players({ user }) {
  const [players, setPlayers] = useState([]);
  const [organizations, setOrganizations] = useState([]);
  const [teams, setTeams] = useState([]);
  const [countries, setCountries] = useState([]);
  const [seasons, setSeasons] = useState([]);
  const [positions, setPositions] = useState([]);
  const [form, setForm] = useState(initialForm);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const navigate = useNavigate();

  const allowed = organizations.filter(org =>
    user?.organizations?.some(m =>
      String(m.id) === String(org.id) && ["OWNER", "ADMIN"].includes(m.role)
    )
  );

  const load = async () => {
    const [p, o, t, c, s, pos] = await Promise.all([
      api.get("players/"), api.get("organizations/"), api.get("teams/"),
      api.get("countries/"), api.get("seasons/"), api.get("positions/")
    ]);

    setPlayers(list(p.data));
    setOrganizations(list(o.data));
    setTeams(list(t.data));
    setCountries(list(c.data));
    setSeasons(list(s.data));
    setPositions(list(pos.data));

    const permitted = list(o.data).filter(org =>
      user?.organizations?.some(m =>
        String(m.id) === String(org.id) && ["OWNER", "ADMIN"].includes(m.role)
      )
    );

    setForm(prev => ({
      ...prev,
      organization: permitted.some(org => String(org.id) === String(prev.organization))
        ? prev.organization : String(permitted[0]?.id || "")
    }));
  };

  useEffect(() => {
    load().catch(err => setError(message(err))).finally(() => setLoading(false));
  }, []);

  const change = e => {
    const { name, value, files } = e.target;
    setForm(prev => ({
      ...prev,
      [name]: name === "photo" ? files[0] : value,
      ...(name === "organization" ? { team: "" } : {})
    }));
  };

  const submit = async e => {
    e.preventDefault();
    setError("");

    if (!form.organization || !form.team || !form.season || !form.nationality || !form.position) {
      setError("Please complete all required selections.");
      return;
    }

    setSaving(true);
    try {
      const data = new FormData();
      Object.entries(form).forEach(([key, value]) => {
        if (value !== null && value !== "") data.append(key, value);
      });

      await api.post("players/", data);
      setForm({ ...initialForm, organization: form.organization });
      await load();
      setError("");
    } catch (err) {
      setError(message(err));
      console.error("Player registration failed:", err.response?.data || err);
    } finally {
      setSaving(false);
    }
  };

  const filtered = players.filter(p =>
    `${p.full_name || ""} ${p.team_name || ""} ${p.position_name || ""} ${p.nationality_name || ""}`
      .toLowerCase().includes(search.toLowerCase())
  );

  const playerTeams = teams.filter(t =>
    String(t.organization) === String(form.organization)
  );

  return (
    <section>
      <h1>Players Management</h1>
      <p>Register players and manage your club player directory.</p>

      {allowed.length > 0 && (
        <form className="team-form" onSubmit={submit}>
          <h2>Register New Player</h2>

          <label>First Name</label>
          <input name="first_name" value={form.first_name} onChange={change} required />

          <label>Middle Name</label>
          <input name="middle_name" value={form.middle_name} onChange={change} />

          <label>Last Name</label>
          <input name="last_name" value={form.last_name} onChange={change} required />

          <label>Preferred Name</label>
          <input name="preferred_name" value={form.preferred_name} onChange={change} />

          <label>Gender</label>
          <select name="gender" value={form.gender} onChange={change}>
            <option value="M">Male</option>
            <option value="F">Female</option>
          </select>

          <label>Date of Birth</label>
          <input type="date" name="date_of_birth" value={form.date_of_birth} onChange={change} required />

          <label>Nationality</label>
          <select name="nationality" value={form.nationality} onChange={change} required>
            <option value="">Select nationality</option>
            {countries.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>

          <label>Player Photo</label>
          <input type="file" name="photo" accept="image/*" onChange={change} />

          <label>Preferred Foot</label>
          <select name="preferred_foot" value={form.preferred_foot} onChange={change}>
            <option value="RIGHT">Right</option>
            <option value="LEFT">Left</option>
            <option value="BOTH">Both</option>
          </select>

          <label>Jersey Name</label>
          <input name="jersey_name" value={form.jersey_name} onChange={change} />

          <label>Height (cm)</label>
          <input type="number" name="current_height_cm" value={form.current_height_cm} onChange={change} />

          <label>Weight (kg)</label>
          <input type="number" name="current_weight_kg" value={form.current_weight_kg} onChange={change} />

          <label>Organization</label>
          <select name="organization" value={form.organization} onChange={change} required>
            <option value="">Select organization</option>
            {allowed.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>

          <label>Team</label>
          <select name="team" value={form.team} onChange={change} required>
            <option value="">Select team</option>
            {playerTeams.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>

          <label>Season</label>
          <select name="season" value={form.season} onChange={change} required>
            <option value="">Select season</option>
            {seasons.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>

          <label>Position</label>
          <select name="position" value={form.position} onChange={change} required>
            <option value="">Select position</option>
            {positions.map(p => <option key={p.id} value={p.id}>{p.name} ({p.short_name})</option>)}
          </select>

          <label>Squad Number</label>
          <input type="number" name="squad_number" value={form.squad_number} onChange={change} />

          <label>Registration Type</label>
          <select name="registration_type" value={form.registration_type} onChange={change}>
            <option value="ACADEMY">Academy</option>
            <option value="PERMANENT">Permanent</option>
            <option value="LOAN">Loan</option>
            <option value="TRIAL">Trial</option>
          </select>

          <label>Registration Start Date</label>
          <input type="date" name="start_date" value={form.start_date} onChange={change} required />

          {error && <p className="error">{error}</p>}

          <button type="submit" disabled={saving || loading}>
            {saving ? "Registering..." : "Register Player"}
          </button>
        </form>
      )}

      {allowed.length === 0 && !loading && (
        <p>You need an active Owner or Admin membership to register players.</p>
      )}

      {loading && <p>Loading players...</p>}

      <h2>Players Directory</h2>
      <input className="search-input" placeholder="Search players..."
        value={search} onChange={e => setSearch(e.target.value)} />

      {error && <p className="error">{error}</p>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Photo</th><th>Player</th><th>Team</th>
              <th>Position</th><th>Nationality</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map(p => (
              
              <tr key={p.id} onClick={() => navigate(`/players/${p.id}`)} style={{ cursor: "pointer" }}>
                <td>
                  {p.person_photo
                    ? <img src={p.person_photo} alt={p.full_name} width="45" height="45" style={{ objectFit: "cover", borderRadius: "50%" }} />
                    : "—"}
                </td>
                <td>{p.full_name}</td>
                <td>{p.team_name || "—"}</td>
                <td>{p.position_name || "—"}</td>
                <td>{p.nationality_name || "—"}</td>
              </tr>
            ))}
            {!loading && !filtered.length && (
              <tr><td colSpan="5">No players found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
