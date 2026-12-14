
const $ = id => document.getElementById(id);

async function api(path, opts = {}) {
    let r = await fetch(path, {
        headers: { "Content-Type": "application/json" },
        ...opts
    });

    let d = await r.json();

    if (!r.ok) {
        throw Error(d.detail || "Request failed");
    }

    return d;
}

function notice(s) {
    $("notice").textContent = s;
}

async function refresh() {
    try {
        const [report, services, events, experiments] =
            await Promise.all([
                api("/api/reports/latest"),
                api("/api/services"),
                api("/api/events?limit=12"),
                api("/api/experiments")
            ]);

        // Main resilience score
        $("score").textContent = report.resilience_score;
        $("healthy").textContent =
            `${report.healthy_services}/${report.total_services}`;
        $("interpretation").textContent =
            report.interpretation + " · live health snapshot";
        $("runs").textContent = experiments.length;

        // New resilience metrics
        $("successRate").textContent =
            `${report.request_success_rate ?? 100}%`;

        $("orderCount").textContent =
            `${report.successful_orders ?? 0} / ${report.total_orders ?? 0}`;

        $("recoveryTime").textContent =
            `${report.average_recovery_seconds ?? 0} s`;

        $("recoveryRate").textContent =
            `${report.experiment_recovery_rate ?? 100}%`;

        // Service health cards
        $("services").innerHTML = services.map(s => `
            <article class="service">
                <div class="service-top">
                    <h3>${s.name}</h3>
                    <span class="status ${s.status === "healthy" ? "" : "bad"}">
                        ${s.status}
                    </span>
                </div>
                <p>${s.details?.status || s.details?.error || "Service status"}</p>
            </article>
        `).join("");

        // Recent event history
        $("events").innerHTML = events.map(e => `
            <tr>
                <td>${new Date(e.at).toLocaleTimeString()}</td>
                <td>${e.kind}</td>
                <td>${e.service || "—"}</td>
                <td>${e.message}</td>
            </tr>
        `).join("") ||
        "<tr><td colspan='4'>No events yet</td></tr>";

    } catch (e) {
        notice("Refresh failed: " + e.message);
        console.error(e);
    }
}

async function runExperiment() {
    try {
        let x = await api("/api/chaos/experiments", {
            method: "POST",
            body: JSON.stringify({
                service: $("service").value,
                fault: $("fault").value,
                duration_seconds: +$("duration").value,
                intensity: +$("intensity").value
            })
        });

        notice(
            `Experiment #${x.experiment_id}: ${x.fault} injected into ${x.service}. Auto-clear in ${x.duration_seconds}s.`
        );

        await refresh();

    } catch (e) {
        notice(e.message);
    }
}

async function placeOrder() {
    try {
        let x = await api("/api/orders", {
            method: "POST",
            body: JSON.stringify({
                product_id: "SKU-1",
                quantity: 1
            })
        });

        notice(`Order ${x.order_id} succeeded.`);
        await refresh();

    } catch (e) {
        notice("Order failed (expected while a fault is active): " + e.message);
        await refresh();
    }
}

async function clearFaults() {
    try {
        await api("/api/chaos/clear", {
            method: "POST"
        });

        notice("Clear-all sent. Checking service health…");
        await refresh();

    } catch (e) {
        notice(e.message);
    }
}

// Initial dashboard load and automatic refresh
refresh();
setInterval(refresh, 5000);

