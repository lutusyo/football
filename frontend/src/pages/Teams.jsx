
import { useEffect, useState } from "react";
import api from "../api/axios";

const categories = ["SENIOR", "RESERVE", "YOUTH", "WOMEN"];
const ages = ["", "U7", "U9", "U11", "U13", "U15", "U17", "U20", "U23", "DEVELOPMENT"];
const list = data => Array.isArray(data) ? data : data?.results || [];
const message = error => {
  const data = error.response?.data;
  return typeof data === "string" ? data : data ? JSON.stringify(data) : "Could not connect to the server.";
};

export default function Teams({ user }) {
  const [teams, setTeams] = useState([]);
  const [organizations, setOrganizations] = useState([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    organization: "", name: "", short_name: "", category: "YOUTH", age_group: "U17"
  });

  const allowed = organizations.filter(org =>
    user?.organizations?.some(
      m => String(m.id) === String(org.id) &&
        ["OWNER", "ADMIN"].includes(m.role)
    )
  );

  const load = async () => {
    const [t, o] = await Promise.all([
      api.get("teams/"),
      api.get("organizations/")
    ]);

    const teamList = list(t.data);
    const orgList = list(o.data);
    const allowedOrgs = orgList.filter(org =>
      user?.organizations?.some(
        m => String(m.id) === String(org.id) &&
          ["OWNER", "ADMIN"].includes(m.role)
      )
    );

    setTeams(teamList);
    setOrganizations(orgList);
    setForm(prev => ({
      ...prev,
      organization: allowedOrgs.some(
        org => String(org.id) === String(prev.organization)
      ) ? prev.organization : String(allowedOrgs[0]?.id || "")
    }));
  };

  useEffect(() => {
    load()
      .catch(err => setError(message(err)))
      .finally(() => setLoading(false));
  }, []);

  const change = e =>
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }));

  const submit = async e => {
    e.preventDefault();
    setError("");

    const organizationId = form.organization;
    if (!organizationId) {
      setError("Please select an organization.");
      return;
    }

    setSaving(true);
    try {
      await api.post("teams/", {
        organization: organizationId,
        name: form.name.trim(),
        short_name: form.short_name.trim(),
        category: form.category,
        age_group: form.age_group
      });

      setForm(prev => ({ ...prev, name: "", short_name: "" }));
      await load();
      setError("");
    } catch (err) {
      setError(message(err));
      console.error("Team creation failed:", err.response?.data || err);
    } finally {
      setSaving(false);
    }
  };

  const filtered = teams.filter(t =>
    `${t.name || ""} ${t.short_name || ""} ${t.category || ""} ${t.age_group || ""} ${t.organization_name || ""}`
      .toLowerCase().includes(search.toLowerCase())
  );

  return (
    <section>
      <h1>Teams Management</h1>
      <p>Manage your club teams and age groups.</p>

      {allowed.length > 0 && (
        <form className="team-form" onSubmit={submit}>
          <h2>Add New Team</h2>

          <label htmlFor="organization">Organization</label>
          <select
            id="organization"
            name="organization"
            value={form.organization}
            onChange={change}
            required
          >
            <option value="">Select organization</option>
            {allowed.map(org => (
              <option key={org.id} value={String(org.id)}>
                {org.name}
              </option>
            ))}
          </select>

          <label htmlFor="name">Team Name</label>
          <input id="name" name="name" value={form.name}
            onChange={change} required maxLength={100} />

          <label htmlFor="short_name">Short Name</label>
          <input id="short_name" name="short_name" value={form.short_name}
            onChange={change} maxLength={30} />

          <label htmlFor="category">Category</label>
          <select id="category" name="category" value={form.category}
            onChange={change} required>
            {categories.map(c => <option key={c} value={c}>{c}</option>)}
          </select>

          <label htmlFor="age_group">Age Group</label>
          <select id="age_group" name="age_group" value={form.age_group} onChange={change}>
            {ages.map(a => (
              <option key={a} value={a}>{a || "Senior / No age group"}</option>
            ))}
          </select>

          <button type="submit" disabled={saving || loading}>
            {saving ? "Saving..." : "Create Team"}
          </button>
        </form>
      )}

      {allowed.length === 0 && !loading && (
        <p>You need an active Owner or Admin membership to create teams.</p>
      )}

      {error && <p className="error">{error}</p>}
      {loading && <p>Loading teams...</p>}

      <input className="search-input" placeholder="Search teams..."
        value={search} onChange={e => setSearch(e.target.value)} />

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Team</th><th>Short Name</th><th>Category</th>
              <th>Age Group</th><th>Organization</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map(t => (
              <tr key={t.id}>
                <td>{t.name}</td>
                <td>{t.short_name || "—"}</td>
                <td>{t.category}</td>
                <td>{t.age_group || "—"}</td>
                <td>{t.organization_name || "—"}</td>
              </tr>
            ))}
            {!loading && !filtered.length && (
              <tr><td colSpan="5">No teams found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
