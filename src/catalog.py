from __future__ import annotations

from typing import List

from src.models import MirrorSource


def get_builtin_sources() -> List[MirrorSource]:
    """返回内置精选镜像源列表（80+ 源，覆盖容器/K8s/Helm/Maven/Gradle/Go/RPM/APT/GitHub）."""
    return [
        # ================= Docker Hub (18 个) =================
        MirrorSource(id="docker-daocloud", tool="docker", name="DaoCloud 道客", url="https://docker.m.daocloud.io", note="白名单加速，常用基础镜像稳定"),
        MirrorSource(id="docker-1ms", tool="docker", name="毫秒镜像 (1ms)", url="https://docker.1ms.run", note="国内高速公益镜像站"),
        MirrorSource(id="docker-1panel", tool="docker", name="1Panel 镜像 (1panel.live)", url="https://docker.1panel.live", note="1Panel 社区镜像加速"),
        MirrorSource(id="docker-xuanyuan", tool="docker", name="轩辕镜像 (xuanyuan.me)", url="https://docker.xuanyuan.me", note="国内 CDN 加速"),
        MirrorSource(id="docker-rat", tool="docker", name="耗子面板 (hub.rat.dev)", url="https://hub.rat.dev", note="社区维护镜像代理"),
        MirrorSource(id="docker-hlmirror", tool="docker", name="HL 镜像 (hlmirror.com)", url="https://docker.hlmirror.com", note="社区公益镜像"),
        MirrorSource(id="docker-unsee", tool="docker", name="Unsee 镜像 (docker-0.unsee.tech)", url="https://docker-0.unsee.tech", note="社区镜像加速"),
        MirrorSource(id="docker-kejilion", tool="docker", name="科技 Lion (docker.kejilion.pro)", url="https://docker.kejilion.pro", note="社区镜像代理"),
        MirrorSource(id="docker-360", tool="docker", name="360 镜像 (hub-mirror.c.163.com 替代)", url="https://hub.crdz.gq", note="备用社区镜像"),
        MirrorSource(id="docker-m-ixdev", tool="docker", name="ixdev 镜像 (docker.m.ixdev.cn)", url="https://docker.m.ixdev.cn", note="社区镜像站"),
        MirrorSource(id="docker-img-registry", tool="docker", name="Docker Proxy (dockerproxy.net)", url="https://dockerproxy.net", note="DockerProxy 公益站"),
        MirrorSource(id="docker-nju", tool="docker", name="南京大学 (docker.nju.edu.cn)", url="https://docker.nju.edu.cn", note="高校镜像站"),
        MirrorSource(id="docker-sjtu", tool="docker", name="上海交大 (docker.mirrors.sjtug.sjtu.edu.cn)", url="https://docker.mirrors.sjtug.sjtu.edu.cn", note="高校镜像站"),
        MirrorSource(id="docker-ustc", tool="docker", name="中科大 (docker.mirrors.ustc.edu.cn)", url="https://docker.mirrors.ustc.edu.cn", note="高校镜像站"),
        MirrorSource(id="docker-tencent", tool="docker", name="腾讯云镜像 (内网极快)", url="https://mirror.ccs.tencentyun.com", note="腾讯云 ECS 推荐"),
        MirrorSource(id="docker-baidu", tool="docker", name="百度云镜像", url="https://mirror.baidubce.com", note="百度云 BCC 推荐"),
        MirrorSource(id="docker-volc", tool="docker", name="火山引擎 CR 镜像", url="https://mirror.volces.com", note="火山引擎内网推荐"),
        MirrorSource(id="docker-official", tool="docker", name="Docker 官方", url="https://registry-1.docker.io", note="官方直连（对照基准）"),

        # ================= K8s / 多仓库镜像 (10 个) =================
        MirrorSource(
            id="k8s-aliyun",
            tool="k8s",
            name="阿里云 K8s 镜像",
            url="https://registry.aliyuncs.com/google_containers",
            extra={
                "registry_map": {
                    "registry.k8s.io": "registry.aliyuncs.com/google_containers",
                    "gcr.io": "registry.aliyuncs.com/google_containers",
                },
                "flat_mode": True,
            },
            note="kubeadm 官方推荐，镜像名扁平映射",
        ),
        MirrorSource(
            id="k8s-daocloud",
            tool="k8s",
            name="DaoCloud m.daocloud.io",
            url="https://k8s.m.daocloud.io",
            extra={
                "registry_map": {
                    "registry.k8s.io": "k8s.m.daocloud.io",
                    "gcr.io": "gcr.m.daocloud.io",
                    "ghcr.io": "ghcr.m.daocloud.io",
                    "quay.io": "quay.m.daocloud.io",
                    "docker.io": "docker.m.daocloud.io",
                },
                "flat_mode": False,
            },
            note="完整支持 k8s / gcr / ghcr / quay 前缀映射",
        ),
        MirrorSource(
            id="k8s-nju",
            tool="k8s",
            name="南京大学镜像站",
            url="https://k8s.nju.edu.cn",
            extra={
                "registry_map": {
                    "registry.k8s.io": "k8s.nju.edu.cn",
                    "gcr.io": "gcr.nju.edu.cn",
                    "ghcr.io": "ghcr.nju.edu.cn",
                    "quay.io": "quay.nju.edu.cn",
                },
                "flat_mode": False,
            },
            note="高校镜像站，全仓库支持",
        ),
        MirrorSource(
            id="k8s-ustc",
            tool="k8s",
            name="中科大 USTC 镜像",
            url="https://gcr.mirrors.ustc.edu.cn",
            extra={
                "registry_map": {
                    "gcr.io": "gcr.mirrors.ustc.edu.cn",
                    "quay.io": "quay.mirrors.ustc.edu.cn",
                },
                "flat_mode": False,
            },
            note="支持 gcr.io / quay.io",
        ),
        MirrorSource(
            id="k8s-dockerproxy",
            tool="k8s",
            name="DockerProxy K8s 代理",
            url="https://k8s.dockerproxy.net",
            extra={
                "registry_map": {
                    "registry.k8s.io": "k8s.dockerproxy.net",
                    "gcr.io": "gcr.dockerproxy.net",
                    "ghcr.io": "ghcr.dockerproxy.net",
                    "quay.io": "quay.dockerproxy.net",
                },
                "flat_mode": False,
            },
            note="社区多仓库前缀代理",
        ),
        MirrorSource(
            id="k8s-lank8s",
            tool="k8s",
            name="LanK8s 镜像",
            url="https://registry.lank8s.cn",
            extra={
                "registry_map": {
                    "registry.k8s.io": "registry.lank8s.cn",
                    "gcr.io": "gcr.lank8s.cn",
                },
                "flat_mode": False,
            },
            note="社区维护的 K8s 镜像代理",
        ),
        MirrorSource(
            id="k8s-1ms",
            tool="k8s",
            name="毫秒镜像 (1ms)",
            url="https://k8s.1ms.run",
            extra={
                "registry_map": {
                    "registry.k8s.io": "k8s.1ms.run",
                    "gcr.io": "gcr.1ms.run",
                    "ghcr.io": "ghcr.1ms.run",
                    "quay.io": "quay.1ms.run",
                },
                "flat_mode": False,
            },
            note="支持多上游前缀",
        ),
        MirrorSource(
            id="k8s-chenshaowen",
            tool="k8s",
            name="swr 华为云 K8s 同步",
            url="https://swr.cn-north-4.myhuaweicloud.com/ddn-k8s/registry.k8s.io",
            extra={
                "registry_map": {
                    "registry.k8s.io": "swr.cn-north-4.myhuaweicloud.com/ddn-k8s/registry.k8s.io",
                    "gcr.io": "swr.cn-north-4.myhuaweicloud.com/ddn-k8s/gcr.io",
                    "ghcr.io": "swr.cn-north-4.myhuaweicloud.com/ddn-k8s/ghcr.io",
                    "quay.io": "swr.cn-north-4.myhuaweicloud.com/ddn-k8s/quay.io",
                },
                "flat_mode": False,
            },
            note="华为云 SWR 社区同步镜像",
        ),
        MirrorSource(
            id="k8s-official",
            tool="k8s",
            name="Kubernetes 官方",
            url="https://registry.k8s.io",
            extra={
                "registry_map": {
                    "registry.k8s.io": "registry.k8s.io",
                    "gcr.io": "gcr.io",
                    "ghcr.io": "ghcr.io",
                    "quay.io": "quay.io",
                },
                "flat_mode": False,
            },
            note="官方直连（对照基准）",
        ),

        # ================= Helm (7 个) =================
        MirrorSource(
            id="helm-aliyun",
            tool="helm",
            name="阿里云 Helm (stable)",
            url="https://kubernetes.oss-cn-hangzhou.aliyuncs.com/charts",
            probe_url="https://kubernetes.oss-cn-hangzhou.aliyuncs.com/charts/index.yaml",
            download_url="https://kubernetes.oss-cn-hangzhou.aliyuncs.com/charts/index.yaml",
            extra={"repo_name": "aliyun"},
        ),
        MirrorSource(
            id="helm-azure",
            tool="helm",
            name="微软中国 Azure (stable)",
            url="https://mirror.azure.cn/kubernetes/charts",
            probe_url="https://mirror.azure.cn/kubernetes/charts/index.yaml",
            download_url="https://mirror.azure.cn/kubernetes/charts/index.yaml",
            extra={"repo_name": "azure"},
        ),
        MirrorSource(
            id="helm-appstore",
            tool="helm",
            name="KubeSphere Chart 源",
            url="https://charts.kubesphere.io/main",
            probe_url="https://charts.kubesphere.io/main/index.yaml",
            download_url="https://charts.kubesphere.io/main/index.yaml",
            extra={"repo_name": "kubesphere"},
        ),
        MirrorSource(
            id="helm-bitnami",
            tool="helm",
            name="Bitnami 官方",
            url="https://charts.bitnami.com/bitnami",
            probe_url="https://charts.bitnami.com/bitnami/index.yaml",
            download_url="https://charts.bitnami.com/bitnami/index.yaml",
            extra={"repo_name": "bitnami"},
        ),
        MirrorSource(
            id="helm-ingress-nginx",
            tool="helm",
            name="Ingress-Nginx 官方",
            url="https://kubernetes.github.io/ingress-nginx",
            probe_url="https://kubernetes.github.io/ingress-nginx/index.yaml",
            download_url="https://kubernetes.github.io/ingress-nginx/index.yaml",
            extra={"repo_name": "ingress-nginx"},
        ),
        MirrorSource(
            id="helm-jetstack",
            tool="helm",
            name="Jetstack (cert-manager)",
            url="https://charts.jetstack.io",
            probe_url="https://charts.jetstack.io/index.yaml",
            download_url="https://charts.jetstack.io/index.yaml",
            extra={"repo_name": "jetstack"},
        ),
        MirrorSource(
            id="helm-prometheus",
            tool="helm",
            name="Prometheus Community",
            url="https://prometheus-community.github.io/helm-charts",
            probe_url="https://prometheus-community.github.io/helm-charts/index.yaml",
            download_url="https://prometheus-community.github.io/helm-charts/index.yaml",
            extra={"repo_name": "prometheus-community"},
        ),

        # ================= Maven (8 个) =================
        MirrorSource(
            id="maven-aliyun",
            tool="maven",
            name="阿里云 Maven (public)",
            url="https://maven.aliyun.com/repository/public",
            probe_url="https://maven.aliyun.com/repository/public/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://maven.aliyun.com/repository/public/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),
        MirrorSource(
            id="maven-huaweicloud",
            tool="maven",
            name="华为云 Maven",
            url="https://repo.huaweicloud.com/repository/maven",
            probe_url="https://repo.huaweicloud.com/repository/maven/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://repo.huaweicloud.com/repository/maven/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),
        MirrorSource(
            id="maven-tencent",
            tool="maven",
            name="腾讯云 Maven",
            url="https://mirrors.cloud.tencent.com/nexus/repository/maven-public",
            probe_url="https://mirrors.cloud.tencent.com/nexus/repository/maven-public/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://mirrors.cloud.tencent.com/nexus/repository/maven-public/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),
        MirrorSource(
            id="maven-163",
            tool="maven",
            name="网易云 Maven",
            url="https://mirrors.163.com/maven/repository/maven-public",
            probe_url="https://mirrors.163.com/maven/repository/maven-public/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://mirrors.163.com/maven/repository/maven-public/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),
        MirrorSource(
            id="maven-aliyun-central",
            tool="maven",
            name="阿里云 Maven (central)",
            url="https://maven.aliyun.com/repository/central",
            probe_url="https://maven.aliyun.com/repository/central/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://maven.aliyun.com/repository/central/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),
        MirrorSource(
            id="maven-google-mirror",
            tool="maven",
            name="Google Maven Central 镜像",
            url="https://maven-central.storage-download.googleapis.com/maven2",
            probe_url="https://maven-central.storage-download.googleapis.com/maven2/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://maven-central.storage-download.googleapis.com/maven2/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),
        MirrorSource(
            id="maven-central",
            tool="maven",
            name="Maven 官方 Central",
            url="https://repo1.maven.org/maven2",
            probe_url="https://repo1.maven.org/maven2/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://repo1.maven.org/maven2/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
        ),

        # ================= Gradle (6 个) =================
        MirrorSource(
            id="gradle-aliyun",
            tool="gradle",
            name="阿里云 Gradle (public+google)",
            url="https://maven.aliyun.com/repository/public",
            probe_url="https://maven.aliyun.com/repository/public/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://maven.aliyun.com/repository/public/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
            extra={
                "google_url": "https://maven.aliyun.com/repository/google",
                "plugin_url": "https://maven.aliyun.com/repository/gradle-plugin",
            },
        ),
        MirrorSource(
            id="gradle-huaweicloud",
            tool="gradle",
            name="华为云 Gradle",
            url="https://repo.huaweicloud.com/repository/maven",
            probe_url="https://repo.huaweicloud.com/repository/maven/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://repo.huaweicloud.com/repository/maven/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
            extra={
                "google_url": "https://repo.huaweicloud.com/repository/maven",
                "plugin_url": "https://repo.huaweicloud.com/repository/maven",
            },
        ),
        MirrorSource(
            id="gradle-tencent",
            tool="gradle",
            name="腾讯云 Gradle",
            url="https://mirrors.cloud.tencent.com/nexus/repository/maven-public",
            probe_url="https://mirrors.cloud.tencent.com/nexus/repository/maven-public/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://mirrors.cloud.tencent.com/nexus/repository/maven-public/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
            extra={
                "google_url": "https://mirrors.cloud.tencent.com/nexus/repository/maven-public",
                "plugin_url": "https://mirrors.cloud.tencent.com/nexus/repository/maven-public",
            },
        ),
        MirrorSource(
            id="gradle-163",
            tool="gradle",
            name="网易云 Gradle",
            url="https://mirrors.163.com/maven/repository/maven-public",
            probe_url="https://mirrors.163.com/maven/repository/maven-public/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://mirrors.163.com/maven/repository/maven-public/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
            extra={
                "google_url": "https://mirrors.163.com/maven/repository/maven-public",
                "plugin_url": "https://mirrors.163.com/maven/repository/maven-public",
            },
        ),
        MirrorSource(
            id="gradle-official",
            tool="gradle",
            name="Maven Central 官方",
            url="https://repo1.maven.org/maven2",
            probe_url="https://repo1.maven.org/maven2/org/slf4j/slf4j-api/maven-metadata.xml",
            download_url="https://repo1.maven.org/maven2/org/springframework/spring-core/6.1.14/spring-core-6.1.14.jar",
            extra={
                "google_url": "https://dl.google.com/dl/android/maven2",
                "plugin_url": "https://plugins.gradle.org/m2",
            },
        ),

        # ================= Go (7 个) =================
        MirrorSource(
            id="go-goproxy-cn",
            tool="go",
            name="七牛云 goproxy.cn",
            url="https://goproxy.cn",
            probe_url="https://goproxy.cn/golang.org/x/text/@latest",
            download_url="https://goproxy.cn/golang.org/x/net/@v/v0.28.0.zip",
        ),
        MirrorSource(
            id="go-aliyun",
            tool="go",
            name="阿里云 GoProxy",
            url="https://mirrors.aliyun.com/goproxy",
            probe_url="https://mirrors.aliyun.com/goproxy/golang.org/x/text/@latest",
            download_url="https://mirrors.aliyun.com/goproxy/golang.org/x/net/@v/v0.28.0.zip",
        ),
        MirrorSource(
            id="go-goproxy-io",
            tool="go",
            name="goproxy.io",
            url="https://goproxy.io",
            probe_url="https://goproxy.io/golang.org/x/text/@latest",
            download_url="https://goproxy.io/golang.org/x/net/@v/v0.28.0.zip",
        ),
        MirrorSource(
            id="go-tencent",
            tool="go",
            name="腾讯云 GoProxy",
            url="https://mirrors.cloud.tencent.com/go",
            probe_url="https://mirrors.cloud.tencent.com/go/golang.org/x/text/@latest",
            download_url="https://mirrors.cloud.tencent.com/go/golang.org/x/net/@v/v0.28.0.zip",
        ),
        MirrorSource(
            id="go-baidu",
            tool="go",
            name="百度云 GoProxy",
            url="https://goproxy.bj.bcebos.com",
            probe_url="https://goproxy.bj.bcebos.com/golang.org/x/text/@latest",
            download_url="https://goproxy.bj.bcebos.com/golang.org/x/net/@v/v0.28.0.zip",
        ),
        MirrorSource(
            id="go-official",
            tool="go",
            name="Go 官方 proxy.golang.org",
            url="https://proxy.golang.org",
            probe_url="https://proxy.golang.org/golang.org/x/text/@latest",
            download_url="https://proxy.golang.org/golang.org/x/net/@v/v0.28.0.zip",
        ),

        # ================= RPM / YUM / DNF (12 个) =================
        MirrorSource(id="rpm-aliyun", tool="rpm", name="阿里云镜像站", url="https://mirrors.aliyun.com", extra={"rpm_prefix": {"rocky": "rockylinux", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}, "k8s_rpm_path": "kubernetes-new/core/stable/v1.31/rpm"}),
        MirrorSource(id="rpm-tuna", tool="rpm", name="清华 TUNA", url="https://mirrors.tuna.tsinghua.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-bfsu", tool="rpm", name="北外 BFSU", url="https://mirrors.bfsu.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-ustc", tool="rpm", name="中科大 USTC", url="https://mirrors.ustc.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-huaweicloud", tool="rpm", name="华为云镜像站", url="https://repo.huaweicloud.com", extra={"rpm_prefix": {"rocky": "rockylinux", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-tencent", tool="rpm", name="腾讯云镜像站", url="https://mirrors.cloud.tencent.com", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-volc", tool="rpm", name="火山引擎镜像站", url="https://mirrors.volces.com", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-163", tool="rpm", name="网易 163 镜像站", url="https://mirrors.163.com", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-sjtu", tool="rpm", name="上海交大 SJTU", url="https://mirror.sjtu.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-nju", tool="rpm", name="南京大学 NJU", url="https://mirror.nju.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-zju", tool="rpm", name="浙江大学 ZJU", url="https://mirrors.zju.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-lzu", tool="rpm", name="兰州大学 LZU", url="https://mirror.lzu.edu.cn", extra={"rpm_prefix": {"rocky": "rocky", "almalinux": "almalinux", "centos": "centos-vault", "openeuler": "openeuler"}}),
        MirrorSource(id="rpm-openeuler-official", tool="rpm", name="openEuler 官方源", url="https://repo.openeuler.org", extra={"only_distros": ["openEuler"], "rpm_prefix": {"openeuler": ""}}, note="openEuler 官方镜像（支持 x86_64 / aarch64）"),
        MirrorSource(id="rpm-kylin-official", tool="rpm", name="银河麒麟官方源 (cs2c)", url="https://update.cs2c.com.cn", extra={"only_distros": ["银河麒麟", "Kylin"]}, note="银河麒麟服务器版 V10 官方源（支持 x86_64 / aarch64）"),
        MirrorSource(id="rpm-anolis-official", tool="rpm", name="龙蜥 Anolis 官方源", url="https://mirrors.openanolis.cn", extra={"only_distros": ["龙蜥", "Anolis"], "rpm_prefix": {"anolis": "anolis"}}, note="OpenAnolis 官方镜像"),
        MirrorSource(id="rpm-opencloudos-official", tool="rpm", name="OpenCloudOS 官方源", url="https://mirrors.opencloudos.tech", extra={"only_distros": ["OpenCloudOS"], "rpm_prefix": {"opencloudos": "opencloudos"}}, note="OpenCloudOS 官方镜像"),

        # ================= APT (Ubuntu / Debian) (12 个) =================
        MirrorSource(id="apt-aliyun", tool="apt", name="阿里云镜像站", url="https://mirrors.aliyun.com", extra={"k8s_deb_path": "kubernetes-new/core/stable/v1.31/deb"}),
        MirrorSource(id="apt-tuna", tool="apt", name="清华 TUNA", url="https://mirrors.tuna.tsinghua.edu.cn"),
        MirrorSource(id="apt-bfsu", tool="apt", name="北外 BFSU", url="https://mirrors.bfsu.edu.cn"),
        MirrorSource(id="apt-ustc", tool="apt", name="中科大 USTC", url="https://mirrors.ustc.edu.cn"),
        MirrorSource(id="apt-huaweicloud", tool="apt", name="华为云镜像站", url="https://repo.huaweicloud.com"),
        MirrorSource(id="apt-tencent", tool="apt", name="腾讯云镜像站", url="https://mirrors.cloud.tencent.com"),
        MirrorSource(id="apt-volc", tool="apt", name="火山引擎镜像站", url="https://mirrors.volces.com"),
        MirrorSource(id="apt-163", tool="apt", name="网易 163 镜像站", url="https://mirrors.163.com"),
        MirrorSource(id="apt-sjtu", tool="apt", name="上海交大 SJTU", url="https://mirror.sjtu.edu.cn"),
        MirrorSource(id="apt-nju", tool="apt", name="南京大学 NJU", url="https://mirror.nju.edu.cn"),
        MirrorSource(id="apt-zju", tool="apt", name="浙江大学 ZJU", url="https://mirrors.zju.edu.cn"),
        MirrorSource(id="apt-official", tool="apt", name="官方归档源", url="http://archive.ubuntu.com", extra={"debian_url": "http://deb.debian.org", "openkylin_url": "http://archive.build.openkylin.top"}),
        MirrorSource(id="apt-openkylin-official", tool="apt", name="openKylin 开放麒麟官方", url="http://archive.build.openkylin.top", extra={"only_distros": ["openKylin"], "openkylin_url": "http://archive.build.openkylin.top"}, note="开放麒麟社区官方源"),

        # ================= GitHub Release / Raw 加速 (16 个) =================
        MirrorSource(id="gh-ghproxy-net", tool="github", name="ghproxy.net", url="https://ghproxy.net/", note="常用前缀代理"),
        MirrorSource(id="gh-ghfast", tool="github", name="ghfast.top", url="https://ghfast.top/", note="高速代理节点"),
        MirrorSource(id="gh-gh-proxy-com", tool="github", name="gh-proxy.com", url="https://gh-proxy.com/", note="公益代理节点"),
        MirrorSource(id="gh-gh-proxy-org", tool="github", name="cdn.gh-proxy.org", url="https://cdn.gh-proxy.org/", note="CDN 代理节点"),
        MirrorSource(id="gh-akams", tool="github", name="github.akams.cn", url="https://github.akams.cn/", note="Akams 代理加速"),
        MirrorSource(id="gh-moeyy", tool="github", name="github.moeyy.xyz", url="https://github.moeyy.xyz/", note="社区代理节点"),
        MirrorSource(id="gh-llkk", tool="github", name="gh.llkk.cc", url="https://gh.llkk.cc/", note="社区代理节点"),
        MirrorSource(id="gh-ddlc", tool="github", name="gh.ddlc.top", url="https://gh.ddlc.top/", note="社区代理节点"),
        MirrorSource(id="gh-con-sh", tool="github", name="gh.con.sh", url="https://gh.con.sh/", note="社区代理节点"),
        MirrorSource(id="gh-ghps-cc", tool="github", name="ghps.cc", url="https://ghps.cc/", note="社区代理节点"),
        MirrorSource(id="gh-mirror-ghproxy", tool="github", name="mirror.ghproxy.com", url="https://mirror.ghproxy.com/", note="经典镜像节点"),
        MirrorSource(id="gh-bgithub", tool="github", name="gh.b52m.cn", url="https://gh.b52m.cn/", note="社区代理节点"),
        MirrorSource(id="gh-proxyd", tool="github", name="github.site", url="https://github.site/", note="社区代理节点"),
        MirrorSource(id="gh-ghp-ci", tool="github", name="ghp.ci", url="https://ghp.ci/", note="社区代理节点"),
        MirrorSource(id="gh-v6-gh-proxy", tool="github", name="v6.gh-proxy.org", url="https://v6.gh-proxy.org/", note="IPv6/双栈代理"),
        MirrorSource(id="gh-direct", tool="github", name="GitHub 官方直连", url="", note="无代理直连（对照基准）"),

        # ================= Python: pip & uv =================
        *[
            MirrorSource(id=f"{t}-{sid}", tool=t, name=name, url=url, note=note)
            for t in ("pip", "uv")
            for sid, name, url, note in [
                ("huaweicloud", "华为云 PyPI", "https://repo.huaweicloud.com/repository/pypi/simple", "企业级 CDN，带宽充足"),
                ("aliyun", "阿里云 PyPI", "https://mirrors.aliyun.com/pypi/simple", "国内高速稳定"),
                ("tuna", "清华 TUNA", "https://pypi.tuna.tsinghua.edu.cn/simple", "高校镜像，同步极快"),
                ("bfsu", "北外 BFSU", "https://mirrors.bfsu.edu.cn/pypi/web/simple", "教育网/公网均快"),
                ("ustc", "中科大 USTC", "https://mirrors.ustc.edu.cn/pypi/simple", "老牌稳定镜像"),
                ("tencent", "腾讯云 PyPI", "https://mirrors.cloud.tencent.com/pypi/simple", "腾讯云机房极速"),
                ("sjtu", "上海交大 SJTU", "https://mirror.sjtu.edu.cn/pypi/web/simple", "高校镜像站"),
                ("nju", "南京大学 NJU", "https://mirror.nju.edu.cn/pypi/web/simple", "高校镜像站"),
                ("official", "PyPI 官方", "https://pypi.org/simple", "官方直连（对照基准）"),
            ]
        ],

        # ================= Conda =================
        MirrorSource(id="conda-tuna", tool="conda", name="清华 TUNA Conda", url="https://mirrors.tuna.tsinghua.edu.cn/anaconda", note="完整同步 main / r / msys2 / conda-forge"),
        MirrorSource(id="conda-bfsu", tool="conda", name="北外 BFSU Conda", url="https://mirrors.bfsu.edu.cn/anaconda", note="教育网与公网高速"),
        MirrorSource(id="conda-ustc", tool="conda", name="中科大 USTC Conda", url="https://mirrors.ustc.edu.cn/anaconda", note="高校老牌镜像"),
        MirrorSource(id="conda-nju", tool="conda", name="南京大学 NJU Conda", url="https://mirror.nju.edu.cn/anaconda", note="同步及时"),
        MirrorSource(id="conda-sjtu", tool="conda", name="上海交大 SJTU Conda", url="https://mirror.sjtu.edu.cn/anaconda", note="高校镜像站"),
        MirrorSource(id="conda-aliyun", tool="conda", name="阿里云 Conda", url="https://mirrors.aliyun.com/anaconda", note="公有云 CDN 加速"),
        MirrorSource(id="conda-official", tool="conda", name="Anaconda 官方", url="https://repo.anaconda.com", note="官方直连（对照基准）"),

        # ================= HuggingFace =================
        MirrorSource(id="hf-mirror", tool="huggingface", name="HF-Mirror 镜像站", url="https://hf-mirror.com", note="国内最常用的 HuggingFace 完整镜像"),
        MirrorSource(id="hf-official", tool="huggingface", name="HuggingFace 官方", url="https://huggingface.co", note="官方直连（对照基准）"),

        # ================= 前端: npm / pnpm / yarn =================
        *[
            MirrorSource(id=f"{t}-{sid}", tool=t, name=name, url=url, note=note)
            for t in ("npm", "pnpm", "yarn")
            for sid, name, url, note in [
                ("npmmirror", "淘宝 npmmirror", "https://registry.npmmirror.com/", "阿里云维护，国内首选"),
                ("huaweicloud", "华为云 npm", "https://repo.huaweicloud.com/repository/npm/", "华为云高速镜像"),
                ("tencent", "腾讯云 npm", "https://mirrors.cloud.tencent.com/npm/", "腾讯云镜像站"),
                ("ustc", "中科大 npm", "https://npmreg.proxy.ustclug.org/", "高校镜像"),
                ("yarn-official", "Yarn 官方", "https://registry.yarnpkg.com/", "Yarn 官方源"),
                ("npm-official", "npm 官方", "https://registry.npmjs.org/", "npm 官方源（对照基准）"),
            ]
        ],

        # ================= Rust: Cargo =================
        MirrorSource(id="cargo-rsproxy", tool="cargo", name="字节跳动 rsproxy.cn", url="https://rsproxy.cn/index/", note="Sparse 协议高速镜像，国内首选"),
        MirrorSource(id="cargo-tuna", tool="cargo", name="清华 TUNA Cargo", url="https://mirrors.tuna.tsinghua.edu.cn/crates.io-index/", note="高校 Sparse 镜像"),
        MirrorSource(id="cargo-ustc", tool="cargo", name="中科大 USTC Cargo", url="https://mirrors.ustc.edu.cn/crates.io-index/", note="高校镜像"),
        MirrorSource(id="cargo-sjtu", tool="cargo", name="上海交大 SJTU Cargo", url="https://mirrors.sjtug.sjtu.edu.cn/crates.io-index/", note="高校镜像"),
        MirrorSource(id="cargo-nju", tool="cargo", name="南京大学 NJU Cargo", url="https://mirror.nju.edu.cn/crates.io-index/", note="高校镜像"),
        MirrorSource(id="cargo-official", tool="cargo", name="crates.io 官方", url="https://index.crates.io/", note="官方直连（对照基准）"),

        # ================= Homebrew (macOS / Linux) =================
        MirrorSource(
            id="brew-tuna",
            tool="homebrew",
            name="清华 TUNA Homebrew",
            url="https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles",
            extra={
                "api_domain": "https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles/api",
                "brew_git": "https://mirrors.tuna.tsinghua.edu.cn/git/homebrew/brew.git",
            },
        ),
        MirrorSource(
            id="brew-ustc",
            tool="homebrew",
            name="中科大 USTC Homebrew",
            url="https://mirrors.ustc.edu.cn/homebrew-bottles",
            extra={
                "api_domain": "https://mirrors.ustc.edu.cn/homebrew-bottles/api",
                "brew_git": "https://mirrors.ustc.edu.cn/brew.git",
            },
        ),
        MirrorSource(
            id="brew-aliyun",
            tool="homebrew",
            name="阿里云 Homebrew",
            url="https://mirrors.aliyun.com/homebrew/homebrew-bottles",
            extra={
                "api_domain": "https://mirrors.aliyun.com/homebrew-bottles/api",
                "brew_git": "https://mirrors.aliyun.com/homebrew/brew.git",
            },
        ),
        MirrorSource(
            id="brew-bfsu",
            tool="homebrew",
            name="北外 BFSU Homebrew",
            url="https://mirrors.bfsu.edu.cn/homebrew-bottles",
            extra={
                "api_domain": "https://mirrors.bfsu.edu.cn/homebrew-bottles/api",
                "brew_git": "https://mirrors.bfsu.edu.cn/git/homebrew/brew.git",
            },
        ),
        MirrorSource(
            id="brew-nju",
            tool="homebrew",
            name="南京大学 NJU Homebrew",
            url="https://mirror.nju.edu.cn/homebrew-bottles",
            extra={
                "api_domain": "https://mirror.nju.edu.cn/homebrew-bottles/api",
                "brew_git": "https://mirror.nju.edu.cn/git/homebrew/brew.git",
            },
        ),
        MirrorSource(
            id="brew-official",
            tool="homebrew",
            name="Homebrew 官方",
            url="https://ghcr.io/v2/homebrew/core",
            probe_url="https://formulae.brew.sh/api/formula.jws.json",
            download_url="https://formulae.brew.sh/api/formula.jws.json",
            extra={
                "api_domain": "https://formulae.brew.sh/api",
                "brew_git": "https://github.com/Homebrew/brew.git",
            },
        ),

        # ================= Alpine Linux (apk) =================
        MirrorSource(id="alpine-aliyun", tool="alpine", name="阿里云 Alpine", url="https://mirrors.aliyun.com/alpine", note="Dockerfile 加速首选"),
        MirrorSource(id="alpine-tuna", tool="alpine", name="清华 TUNA Alpine", url="https://mirrors.tuna.tsinghua.edu.cn/alpine", note="高校高速镜像"),
        MirrorSource(id="alpine-bfsu", tool="alpine", name="北外 BFSU Alpine", url="https://mirrors.bfsu.edu.cn/alpine", note="高校镜像"),
        MirrorSource(id="alpine-ustc", tool="alpine", name="中科大 USTC Alpine", url="https://mirrors.ustc.edu.cn/alpine", note="高校镜像"),
        MirrorSource(id="alpine-tencent", tool="alpine", name="腾讯云 Alpine", url="https://mirrors.cloud.tencent.com/alpine", note="腾讯云高速"),
        MirrorSource(id="alpine-sjtu", tool="alpine", name="上海交大 SJTU Alpine", url="https://mirror.sjtu.edu.cn/alpine", note="高校镜像"),
        MirrorSource(id="alpine-nju", tool="alpine", name="南京大学 NJU Alpine", url="https://mirror.nju.edu.cn/alpine", note="高校镜像"),
        MirrorSource(id="alpine-official", tool="alpine", name="Alpine 官方", url="https://dl-cdn.alpinelinux.org/alpine", note="官方直连（对照基准）"),

        # ================= Arch Linux (pacman) =================
        MirrorSource(id="arch-tuna", tool="arch", name="清华 TUNA Arch", url="https://mirrors.tuna.tsinghua.edu.cn/archlinux", note="国内同步极快"),
        MirrorSource(id="arch-ustc", tool="arch", name="中科大 USTC Arch", url="https://mirrors.ustc.edu.cn/archlinux", note="老牌高校源"),
        MirrorSource(id="arch-aliyun", tool="arch", name="阿里云 Arch", url="https://mirrors.aliyun.com/archlinux", note="公有云 CDN"),
        MirrorSource(id="arch-bfsu", tool="arch", name="北外 BFSU Arch", url="https://mirrors.bfsu.edu.cn/archlinux", note="高校镜像"),
        MirrorSource(id="arch-tencent", tool="arch", name="腾讯云 Arch", url="https://mirrors.cloud.tencent.com/archlinux", note="腾讯云镜像"),
        MirrorSource(id="arch-sjtu", tool="arch", name="上海交大 SJTU Arch", url="https://mirrors.sjtug.sjtu.edu.cn/archlinux", note="高校镜像"),
        MirrorSource(id="arch-nju", tool="arch", name="南京大学 NJU Arch", url="https://mirror.nju.edu.cn/archlinux", note="高校镜像"),
        MirrorSource(id="arch-official", tool="arch", name="Arch 官方 GeoMirror", url="https://geo.mirror.pkgbuild.com", note="官方全球路由（对照基准）"),
    ]
