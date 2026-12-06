from __future__ import annotations

from pathlib import Path

from src.applier import build_apply_plan, build_image_pull_script, rewrite_github_url, rewrite_image_ref
from src.catalog import get_builtin_sources
from src.models import LOCAL_HOST, MirrorSource, SpeedResult, TargetHost
from src.speedtest import compute_rankings, resolve_urls
from src.storage import ConfigStorage


def test_builtin_catalog_covers_all_tools():
    sources = get_builtin_sources()
    tools = {s.tool for s in sources}
    expected = {
        "docker", "k8s", "helm",
        "pip", "uv", "conda", "huggingface",
        "npm", "pnpm", "yarn",
        "maven", "gradle", "go", "cargo",
        "rpm", "apt", "alpine", "arch", "homebrew",
        "github",
    }
    assert expected.issubset(tools)
    assert len(sources) >= 160


def test_compute_rankings_weights():
    results = {
        "fast": SpeedResult(source_id="fast", latency_best_ms=30.0, latency_median_ms=35.0, download_mbs=20.0, ok=True),
        "slow": SpeedResult(source_id="slow", latency_best_ms=300.0, latency_median_ms=320.0, download_mbs=2.0, ok=True),
        "dead": SpeedResult(source_id="dead", ok=False, error="timeout"),
    }
    ranked = compute_rankings(results)
    assert ranked["fast"].rank == 1
    assert ranked["slow"].rank == 2
    assert ranked["dead"].rank is None
    assert ranked["fast"].score > ranked["slow"].score


def test_image_rewrite_and_pull_script():
    aliyun = next(s for s in get_builtin_sources() if s.id == "k8s-aliyun")
    orig, accel = rewrite_image_ref("registry.k8s.io/coredns/coredns:v1.11.1", aliyun)
    assert orig == "registry.k8s.io/coredns/coredns:v1.11.1"
    assert accel == "registry.aliyuncs.com/google_containers/coredns:v1.11.1"

    daocloud = next(s for s in get_builtin_sources() if s.id == "k8s-daocloud")
    orig2, accel2 = rewrite_image_ref("ghcr.io/actions/runner:latest", daocloud)
    assert accel2 == "ghcr.m.daocloud.io/actions/runner:latest"

    script = build_image_pull_script(
        "registry.k8s.io/pause:3.9\nnginx:alpine",
        daocloud,
        runtime="ctr",
        export_tar=True,
    )
    assert "ctr -n k8s.io images pull k8s.m.daocloud.io/pause:3.9" in script
    assert "ctr -n k8s.io images tag k8s.m.daocloud.io/pause:3.9 registry.k8s.io/pause:3.9" in script
    assert "ctr -n k8s.io images export images-bundle.tar" in script


def test_github_rewrite():
    gh = next(s for s in get_builtin_sources() if s.id == "gh-ghproxy-net")
    url = rewrite_github_url("https://github.com/cli/cli/releases/download/v2.58.0/gh.tar.gz", gh)
    assert url == "https://ghproxy.net/https://github.com/cli/cli/releases/download/v2.58.0/gh.tar.gz"


def test_apply_plans_for_remote_linux():
    remote = TargetHost(id="s1", name="k8s-master", host="10.0.0.10", username="root")
    for tool, sub in [
        ("docker", "Docker (daemon.json)"),
        ("docker", "containerd (hosts.toml)"),
        ("k8s", "registry.k8s.io"),
        ("helm", "stable / bitnami"),
        ("maven", ""),
        ("gradle", ""),
        ("go", ""),
        ("rpm", "Rocky Linux 9"),
        ("rpm", "CentOS 7"),
        ("rpm", "EPEL 9 (RHEL/Rocky/Alma 9)"),
        ("rpm", "EPEL 7 (CentOS 7)"),
        ("rpm", "openEuler 24.03 LTS (含 EPOL)"),
        ("rpm", "银河麒麟 V10 SP3 (Kylin)"),
        ("rpm", "龙蜥 Anolis OS 8"),
        ("rpm", "OpenCloudOS 9"),
        ("rpm", "Docker CE (YUM/DNF 软件包源)"),
        ("rpm", "Kubernetes v1.31 (YUM 软件包源)"),
        ("apt", "Ubuntu 24.04 (noble)"),
        ("apt", "Debian 12 (bookworm)"),
        ("apt", "openKylin 2.0 (nile)"),
        ("apt", "Docker CE (APT 软件包源)"),
        ("apt", "Kubernetes v1.31 (APT 软件包源)"),
        ("alpine", "Alpine 3.20"),
        ("arch", "Arch Linux (/etc/pacman.d/mirrorlist)"),
        ("pip", ""),
        ("uv", ""),
        ("conda", ""),
        ("huggingface", ""),
        ("npm", ""),
        ("pnpm", ""),
        ("yarn", ""),
        ("cargo", ""),
        ("homebrew", "zsh (~/.zshrc)"),
    ]:
        src = next(s for s in get_builtin_sources() if s.tool == tool)
        plan = build_apply_plan(src, remote, sub_option=sub)
        assert plan.shell_script.strip() != ""
        assert plan.target_path.strip() != ""


def test_resolve_urls_k8s_unsupported():
    aliyun = next(s for s in get_builtin_sources() if s.id == "k8s-aliyun")
    _, _, mode = resolve_urls(aliyun, "quay.io")
    assert mode == "unsupported"


def test_storage_crud_and_export(tmp_path: Path):
    store = ConfigStorage(base_dir=tmp_path)
    custom = MirrorSource(id="custom-1", tool="docker", name="MyHarbor", url="https://harbor.local", builtin=False)
    store.upsert_source(custom)
    assert any(s.id == "custom-1" for s in store.get_sources("docker"))

    export_file = tmp_path / "export.json"
    store.export_sources_json(export_file, "docker")
    assert export_file.exists()

    store.delete_source("custom-1")
    assert not any(s.id == "custom-1" for s in store.get_sources("docker"))


def test_expanded_catalog_and_subscription_parsers(tmp_path: Path):
    from src.models import SubscriptionFeed
    from src.updater import parse_feed_content

    sources = get_builtin_sources()
    assert len(sources) >= 80

    # Goodrain JSON
    f1 = SubscriptionFeed(id="f1", name="goodrain", tool="docker", url="https://x", parser="goodrain_docker")
    parsed1 = parse_feed_content(f1, '{"mirrors": [{"url": "https://docker.new1.example", "note": "测试"}]}')
    assert len(parsed1) == 1 and parsed1[0].url == "https://docker.new1.example"

    # MirrorHub JSON
    f2 = SubscriptionFeed(id="f2", name="mh", tool="github", url="https://x", parser="mirrorhub_github")
    parsed2 = parse_feed_content(
        f2,
        '{"nodes": [{"domain": "gh.new2.example", "capabilities": ["raw", "release"]}, {"domain": "api.only", "capabilities": ["api"]}]}',
    )
    assert len(parsed2) == 1 and parsed2[0].url == "https://gh.new2.example/"

    # dongyubin Markdown
    f3 = SubscriptionFeed(id="f3", name="dyb", tool="docker", url="https://x", parser="dockerhub_md")
    parsed3 = parse_feed_content(f3, '"registry-mirrors": ["https://proxy.vvvv.ee", "https://docker.1ms.run"]')
    assert {p.url for p in parsed3} == {"https://proxy.vvvv.ee", "https://docker.1ms.run"}

    # Merge + disable + re-enable on rediscovery
    store = ConfigStorage(base_dir=tmp_path)
    added, updated = store.merge_discovered_sources(parsed1)
    assert added == 1 and updated == 0
    store.disable_sources([parsed1[0].id])
    assert not any(s.id == parsed1[0].id for s in store.get_sources("docker"))
    added2, updated2 = store.merge_discovered_sources(parsed1)
    assert added2 == 0 and updated2 == 1
    assert any(s.id == parsed1[0].id for s in store.get_sources("docker"))
