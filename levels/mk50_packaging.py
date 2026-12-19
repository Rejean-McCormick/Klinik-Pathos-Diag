from __future__ import annotations
import email.parser, hashlib, json, re, zipfile
from pathlib import Path
from ._mk_common import frontend_assets, mkcfg, parse_pinned_requirements, read_json, sha256, target


def verify_delivery_manifest(root: Path, manifest: dict, expected_version: str) -> list[dict]:
    """Check both declared bytes AND full source coverage, without executing target code.

    This mirrors the recorded MediKristal delivery-manifest/2 inclusion policy.
    Snapshot dump metadata and diagnostic output are not product source files.
    """
    excluded_dirs = {'.git', '.levelupdiag', '.pytest_cache', '__pycache__',
                     '.venv', 'venv', 'dist', 'build', 'levelupdiag_zip_runs'}
    excluded_dirs.update({".local", "pytest-of-agent"})
    excluded_files = {'manifest.json', '.coverage', 'SMARTDUMP_INDEX.txt',
                      'Launch_MULTiSmartDump.lnk'}
    excluded_suffixes = {'.pyc', '.pyo', '.zip', '.whl'}
    expected = set()
    for path in root.rglob('*'):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if (len(rel.parts)==5 and rel.parts[0] in {"preuves-2.7","preuves-2.8"}
                and rel.parts[1:4]==("native-workspace-observation","build","v9")
                and rel.name in {"state-snapshot.json","build-receipt.json"}):
            expected.add(rel.as_posix())
            continue
        if any(part in excluded_dirs or part.endswith('.egg-info') for part in rel.parts[:-1]):
            continue
        if rel.name in excluded_files or rel.suffix in excluded_suffixes:
            continue
        expected.add(rel.as_posix())
    issues = []
    if manifest.get('format') != 'medikristal.delivery-manifest/2':
        issues.append({'path': 'manifest.json', 'reason': 'unsupported_format'})
    if manifest.get('api_version') != expected_version:
        issues.append({'path': 'manifest.json', 'reason': 'wrong_api_version'})
    rows = manifest.get('files')
    if not isinstance(rows, list):
        return issues + [{'path': 'manifest.json', 'reason': 'files_not_an_array'}]
    declared = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('path'), str):
            issues.append({'path': 'manifest.json', 'reason': 'invalid_entry'})
            continue
        rel = Path(row['path'])
        key = rel.as_posix()
        if rel.is_absolute() or '..' in rel.parts or not (root / rel).resolve().is_relative_to(root.resolve()):
            issues.append({'path': key, 'reason': 'unsafe_path'})
            continue
        if key in declared:
            issues.append({'path': key, 'reason': 'duplicate_entry'})
            continue
        declared.add(key)
        if key not in expected:
            issues.append({'path': key, 'reason': 'unexpected_entry'})
            continue
        path = root / rel
        if not path.is_file():
            issues.append({'path': key, 'reason': 'missing'})
            continue
        actual = sha256(path)
        size = path.stat().st_size
        if actual != row.get('sha256') or size != row.get('bytes'):
            issues.append({'path': key, 'reason': 'hash_or_size', 'sha256': actual, 'bytes': size})
    for missing in sorted(expected - declared):
        if not _klinik_is_ignored_root_utility(root, missing):
            issues.append({'path': missing, 'reason': 'unlisted_source_file'})
    return issues


def verify_sbom_lock(root: Path, sbom: dict) -> list[dict]:
    """Check exact pinned names, extras, versions and lock bytes, not counts only."""
    path = root / 'backend/requirements.lock'
    requirements = parse_pinned_requirements(path)
    components = sbom.get('components', [])
    if not isinstance(components, list):
        return [{'reason': 'invalid_components'}]
    errors = []
    locked = {(name, version) for name, version in requirements}
    from_sbom = {(re.sub(r'[-_.]+', '-', c.get('name', '')).lower(), c.get('version')) for c in components}
    if len(locked) != len(requirements) or from_sbom != locked or len(components) != len(requirements):
        errors.append({'reason': 'lock_component_set_mismatch'})
    prop_list = sbom.get('metadata', {}).get('properties', [])
    props = {x.get('name'): x.get('value') for x in prop_list if isinstance(x, dict)}
    actual_digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if props.get('medikristal:requirements-lock-sha256') != actual_digest:
        errors.append({'reason': 'stale_or_missing_lock_digest'})
    # The lock has one approved optional extra (psycopg[binary]). Flattened
    # name/version equality must not obscure a change in packaging semantics.
    declared_extras = {}
    for c in components:
        properties = c.get('properties', [])
        parsed = {x.get('name'): x.get('value') for x in properties if isinstance(x, dict)}
        if parsed.get('medikristal:extras'):
            declared_extras[re.sub(r'[-_.]+', '-', c['name']).lower()] = parsed['medikristal:extras']
    observed_extras = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.fullmatch(r'([A-Za-z0-9_.-]+)(?:\[([^]]+)\])?==([^\s;]+)', line)
        if m and m.group(2):
            observed_extras[re.sub(r'[-_.]+', '-', m.group(1)).lower()] = ','.join(sorted(x.strip() for x in m.group(2).split(',')))
    if declared_extras != observed_extras:
        errors.append({'reason': 'extras_mismatch', 'lock': observed_extras, 'sbom': declared_extras})
    return errors


def run(cfg, report):
    root=target(cfg); expected=mkcfg(cfg)
    # Verify declared entries and independently enumerate required source files.
    # A truncated manifest must never get a false PASS merely because each
    # remaining listed hash is accurate.
    try:
        manifest = read_json(root / 'manifest.json')
        bad = verify_delivery_manifest(root, manifest, str(expected.get('expected_version', '')))
        report.add('medikristal.delivery.manifest_hashes', 'FAIL' if bad else 'PASS', 'delivery',
                   'Source manifest hashes, declared members and complete source inventory agree.' if not bad else
                   'Source manifest has missing, unlisted, duplicate, unsafe or stale entries.',
                   evidence=bad[:100] if bad else {'files': len(manifest['files'])})
    except Exception as exc:
        report.add('medikristal.delivery.manifest_hashes', 'FAIL', 'delivery',
                   'Delivery manifest could not be verified.', evidence=f'{type(exc).__name__}: {exc}')

    sums=root/'dist/SHA256SUMS'; wheels=list((root/'dist').glob('medikristal-*.whl')) if (root/'dist').exists() else []
    wheel=wheels[0] if len(wheels)==1 else None
    sum_ok=False; declared=None
    if wheel and sums.is_file():
        for line in sums.read_text(encoding='utf-8').splitlines():
            parts=line.split()
            if len(parts)>=2 and Path(parts[-1]).name==wheel.name: declared=parts[0]; break
        sum_ok=declared==sha256(wheel)
    report.add('medikristal.delivery.wheel_checksum','PASS' if sum_ok else 'FAIL','delivery',
               'Wheel checksum matches dist/SHA256SUMS.' if sum_ok else 'Wheel or matching SHA256SUMS entry is missing/stale.',
               evidence={'wheel':wheel.name if wheel else None,'declared':declared,'actual':sha256(wheel) if wheel else None})

    wheel_errors=[]; metadata={}
    if wheel:
        try:
            with zipfile.ZipFile(wheel) as z:
                names=set(z.namelist())
                meta_names=[x for x in names if x.endswith('.dist-info/METADATA')]
                if len(meta_names)!=1: wheel_errors.append('METADATA missing/ambiguous')
                else:
                    text=z.read(meta_names[0]).decode('utf-8','replace')
                    msg=email.parser.Parser().parsestr(text); metadata={'Name':msg.get('Name'),'Version':msg.get('Version')}
                    if msg.get('Name')!='medikristal' or msg.get('Version')!=expected.get('expected_version'): wheel_errors.append('package identity/version mismatch')
                if cfg.get("klinik"):
                    package=root/"backend/medikristal"
                    for item in package.rglob("*"):
                        if item.is_file() and (item.suffix==".py" or item.suffix==".json") and "__pycache__" not in item.parts:
                            member="medikristal/"+item.relative_to(package).as_posix()
                            if member not in names or z.read(member)!=item.read_bytes():
                                wheel_errors.append(member)
                for name in ('openapi.json','domain.schema.json','traceability.json'):
                    member=f'medikristal/_assets/contracts/{name}'
                    if member not in names or z.read(member)!=(root/'contracts'/name).read_bytes(): wheel_errors.append(member)
                for name in sorted(set(frontend_assets(expected)) | {x.relative_to(root/"frontend").as_posix() for x in (root/"frontend").rglob("*") if x.is_file()}):
                    member=f'medikristal/_assets/frontend/{name}'
                    if member not in names or z.read(member)!=(root/'frontend'/name).read_bytes(): wheel_errors.append(member)
        except Exception as exc: wheel_errors.append(f'{type(exc).__name__}: {exc}')
    else: wheel_errors.append('wheel missing')
    report.add('medikristal.delivery.wheel_contents','FAIL' if wheel_errors else 'PASS','delivery',
               'Wheel metadata and embedded runtime assets match repository sources.' if not wheel_errors else 'Wheel contents are stale or incomplete.',
               evidence=wheel_errors or metadata)

    sbom_errors=[]
    try:
        sbom=read_json(root/'sbom.cdx.json')
        sbom_errors.extend(verify_sbom_lock(root, sbom))
        app=sbom.get('metadata',{}).get('component',{})
        if app.get('name')!='medikristal' or app.get('version')!=expected.get('expected_version'):
            sbom_errors.append({'reason':'metadata_component_mismatch','component':app})
    except Exception as exc:
        sbom_errors.append(f'{type(exc).__name__}: {exc}')
    report.add('medikristal.delivery.sbom_lock_alignment','FAIL' if sbom_errors else 'PASS','delivery',
               'SBOM direct components, optional extras and exact lock SHA-256 agree.' if not sbom_errors else
               'SBOM and pinned runtime lock differ or evidence is incomplete.',
               evidence=sbom_errors or {'components':len(sbom['components'])})

    try:
        snaps=read_json(root/'source-snapshots.json').get('snapshots',[])
        if cfg.get("klinik"):
            roots=[Path(x) for x in cfg["klinik"].get("source_snapshot_roots",[])]
            verdict,evidence=attest_source_snapshots(snaps,roots)
            report.add("medikristal.delivery.source_snapshot_attestation",verdict,"delivery",
                       "Historical archive descriptors reconciled against available exact local originals; missing incomplete descriptors remain failures.",
                       evidence=evidence)
        else:
            malformed=[row.get("filename") for row in snaps if not re.fullmatch(r"[a-f0-9]{64}",str(row.get("sha256",""))) or int(row.get("size_bytes",0))<=0 or int(row.get("entries",0))<=0]
            report.add("medikristal.delivery.source_snapshot_attestation","FAIL" if not snaps or malformed else "WARN","delivery",
                       "Source archive descriptor metadata; original archives not reverified.",
                       evidence={"snapshots":len(snaps),"malformed":malformed})
    except Exception as exc:
        report.add("medikristal.delivery.source_snapshot_attestation","FAIL","delivery","Source snapshot provenance descriptor could not be parsed.",evidence=str(exc))


def attest_source_snapshots(snaps, roots):
    """Find only named, hash-pinned historical ZIPs, never trust a filename alone."""
    from os import walk
    rows=[]; names=set(); failures=[]; unverified=[]
    for row in snaps:
        name=row.get("filename")
        if (not isinstance(name,str) or Path(name).name!=name or "/" in name or chr(92) in name
                or name in names or not re.fullmatch(r"[a-f0-9]{64}",str(row.get("sha256","")))
                or type(row.get("size_bytes")) is not int or row["size_bytes"]<=0
                or ("entries" in row and (type(row["entries"]) is not int or row["entries"]<=0))):
            failures.append({"filename":name,"reason":"invalid_descriptor"}); continue
        names.add(name)
    wanted={x["filename"]:x for x in snaps if isinstance(x,dict) and x.get("filename") in names}
    candidates={name:[] for name in names}
    # Search read-only, bounded by known locations. Never descend into data, venvs or Git.
    exclusions={".git",".local",".levelupdiag","referenceData".casefold(),"runtime","node_modules",".venv","venv","build","dist",".cache","__pycache__","site-packages","medikristal-donnees","corpus-bridges","pathos-staging-01","pathos-medical-02"}
    for root in roots:
        if not root.is_dir(): continue
        for folder,dirs,files in walk(root,followlinks=False):
            base=Path(folder)
            if len(base.relative_to(root).parts)>=5:
                dirs[:]=[]
            else:
                dirs[:]=[d for d in dirs if d.casefold() not in exclusions and not (base/d).is_symlink()]
            for name in names.intersection(files):
                candidates[name].append(base/name)
    for name,row in sorted(wanted.items()):
        matched=None; invalid=0
        for path in candidates[name]:
            try:
                if path.is_symlink() or path.stat().st_size!=row["size_bytes"] or sha256(path)!=row["sha256"]:
                    invalid+=1;continue
                with zipfile.ZipFile(path) as archive:
                    count=len(archive.infolist())
                    if count<=0 or archive.testzip() is not None or ("entries" in row and row["entries"]!=count):
                        invalid+=1;continue
                matched={"filename":name,"entries":count,"sha256":row["sha256"],"bytes":row["size_bytes"],"path":str(path),"status":"verified_original"};break
            except (OSError,ValueError,RuntimeError,zipfile.BadZipFile):
                invalid+=1
        if matched: rows.append(matched)
        elif "entries" not in row or invalid:
            failures.append({"filename":name,"reason":"incomplete_descriptor_original_missing_or_invalid","candidates_rejected":invalid})
        else:
            unverified.append({"filename":name,"reason":"complete_historical_descriptor_original_absent"})
    return ("FAIL" if failures or not snaps else "WARN" if unverified else "PASS"), {"verified":rows,"unverified":unverified,"failures":failures}


def _klinik_is_ignored_root_utility(root, relative):
    """Only the two explicitly agreed root maintenance utilities, if Git confirms
    they are ignored AND not tracked. Fail closed on any Git/path error."""
    import pathlib
    import subprocess
    import os
    try:
        repo=pathlib.Path(root).resolve()
        key=str(relative).replace(chr(92),"/")
        if key not in {"GitSink.bat","ZmartZnap.pyw"}:
            return False
        expected=repo/key
        if not expected.is_file() or expected.is_symlink():
            return False
        env=dict(os.environ,GIT_OPTIONAL_LOCKS="0")
        for k in ("GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE"):
            env.pop(k,None)
        top=subprocess.run(["git","-C",str(repo),"rev-parse","--show-toplevel"],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=10)
        if top.returncode!=0 or pathlib.Path(top.stdout.decode("utf-8").strip()).resolve()!=repo:
            return False
        ignored=subprocess.run(["git","-C",str(repo),"check-ignore","--",key],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=10)
        tracked=subprocess.run(["git","-C",str(repo),"ls-files","--error-unmatch","--",key],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=10)
        return ignored.returncode==0 and tracked.returncode==1
    except (OSError,ValueError,subprocess.SubprocessError):
        return False

