import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { gunzipSync } from 'three/addons/libs/fflate.module.js';

const $ = s => document.querySelector(s);
const liteOnly = !$('#model').firstChild;
const lite = liteOnly || new URLSearchParams(location.search).get('lite') === '1';
let layout, maps, gallery, canopy, views, timer, failed = false;
const categories = { land:'公共地标', teach:'教学科研', dorm:'生活服务', sport:'体育运动' };
function fail(error) {
  if (failed) return;
  failed = true;
  clearTimeout(timer);
  const status = $('#status');
  const phase = status.dataset.phase || '读取页面数据';
  const noGL = phase === '启动 WebGL 2';
  const hint = noGL ? '两种三维模式都需要 WebGL 2。请查看导览图，或开启浏览器硬件加速。' :
    (liteOnly ? '请查看导览图，并检查轻量版文件是否完整。' :
    (error.name === 'TimeoutError' ? '等待超时。可先看平面图，或使用轻量模式。' : '请检查文件是否完整，或切换轻量模式。'));
  $('#stage').textContent = phase + '未完成。' + hint;
  status.dataset.failed = 'true';
  status.hidden = false;
  $('#retry').hidden = noGL || liteOnly;
  if (lite && !liteOnly) {
    $('#retry').href = '?lite=0';
    $('#retry').textContent = '正常模式重试';
  }
  for (const el of document.querySelectorAll('nav,#search,aside,#light,#info')) el.hidden = true;
  delete $('#campus').dataset.ready;
  console.warn(phase,error);
}

function progress(label) {
  if (failed) throw Error('已停止加载');
  $('#status').dataset.phase = label;
  $('#stage').textContent = label + '…';
  clearTimeout(timer);
  timer = setTimeout(()=>fail(new DOMException(label,'TimeoutError')),20000);
}
function bytes(str) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(str);
  const s = atob(str), data = new Uint8Array(s.length);
  for (let i=0;i<s.length;i++) data[i] = s.charCodeAt(i);
  return data;
}

const picture = $('#picture'), full = $('#picture img'), detail = $('#detail');
$('#plan .close').onclick = event => {
  if ($('#plan').open) { event.preventDefault(); $('#plan').close(); }
};
$('#map').onclick = () => {
  $('#mapzoom').checked = false;
  $('#plan').showModal();
};
$('#mapzoom').onchange = () => {
  const box = $('#plan .scroll');
  box.scrollTo((box.scrollWidth-box.clientWidth)/2, (box.scrollHeight-box.clientHeight)/2);
};
$('#picture button').onclick = () => picture.close();
detail.onclick = () => {
  picture.removeAttribute('data-zoom');
  full.setAttribute('aria-pressed','false');
  full.src = $('#detail img').src;
  picture.showModal();
};
full.onclick = () => {
  const zoom = picture.toggleAttribute('data-zoom');
  full.setAttribute('aria-pressed',String(zoom));
  const box = full.parentElement;
  box.scrollTo((box.scrollWidth-box.clientWidth)/2, (box.scrollHeight-box.clientHeight)/2);
};
full.onkeydown = e => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); full.click(); }
};

function ripples() {
  // Tileable tangent-space normals, not a flat blue disc in the lake.
  const n = 256, pixels = new Uint8Array(n*n*4);
  for (let i=0;i<n*n;i++) {
    const u = i%n*2*Math.PI/n, v = Math.floor(i/n)*2*Math.PI/n;
    const a = Math.sin(22*v + 4*Math.sin(3*u)) + Math.sin(31*v + 5*u);
    const b = Math.cos(12*u + 24*v) + Math.cos(56*v - 7*u);
    pixels.set([128+19*b,128+26*a,246,255],4*i);
  }
  const texture = new T.DataTexture(pixels,n,n);
  texture.wrapS = texture.wrapT = T.RepeatWrapping;
  texture.magFilter = T.LinearFilter;
  texture.minFilter = T.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

async function finishes(model) {
  // The GLB keeps compact solid materials. Only the viewer supplies ground UVs and sky reflections.
  const loader = new T.TextureLoader();
  const textures = {};
  await Promise.all(Object.entries(maps).map(async ([key, src]) => {
    const t = await loader.loadAsync('data:image/jpeg;base64,'+src);
    t.colorSpace = T.SRGBColorSpace;
    if (key === 'sky') {
      // Bound the cost of the browser's prefiltered reflection cubemap.
      const small = document.createElement('canvas');
      small.width = 512;
      small.height = 256;
      small.getContext('2d').drawImage(t.image,0,0,512,256);
      t.image = small;
      t.mapping = T.EquirectangularReflectionMapping;
    } else t.wrapS = t.wrapT = T.RepeatWrapping;
    textures[key] = t;
  }));
  const surfaces = {
    Lawn:['grass_ground',12,0x779050], Lawn_Axis:['grass_ground',8,0x8e9f51],
    Turf:['grass_ground',8,0x448657], Turf_Light:['grass_ground',8,0x5a9960],
    Sidewalk:['concrete_pavement_02',2.5,0xb5b4ad], Plaza_Stone:['concrete_pavement_02',3.6,0xd1cec4],
    Road_Asphalt:['clean_asphalt',4,0x56585b], Granite:['granite_tile_03',5,0xe8cdb9],
    Entry_Steps:['granite_tile_03',3.2,0xbfbdb6], Gate_Monument:['granite_tile_03',3,0xf0d2b9],
    Gate_Tiles:['concrete_pavement_02',4,0xd1c5b0],
    Water:[null,18,0x316775],
  };
  model.traverse(obj => {
    if (!obj.isMesh) return;
    const {geometry, material} = obj;
    if (/^(Glass_|Water|Sign_|Library_(Lake_)?Doors)/.test(material.name)) {
      material.envMap = textures.sky;
      material.envMapIntensity = 1.08;
    }
    const surface = surfaces[material.name];
    if (!surface) return;
    const [key, metres, color] = surface;
    material.color.setHex(color);
    if (material.name === 'Lawn') {
      // At a campus-wide zoom, a pixel can span several metres. Bias only
      // the underlying soil: offsetting the lake itself submerges the quay.
      material.polygonOffset = true;
      material.polygonOffsetFactor = .065;
      material.polygonOffsetUnits = 3;
    }
    if (key) {
      material.color.multiplyScalar(2.15);
      material.map = textures[key];
    } else {
      material.normalMap = ripples();
      material.normalScale.set(.5,.5);
      material.roughness = .23;
      material.metalness = .48;
    }
    const {position,normal} = geometry.attributes;
    const uv = new Float32Array(position.count*2);
    for (let i=0;i<position.count;i++) {
      const side = Math.abs(normal.getY(i)) < .5;
      uv[i*2] = (side && Math.abs(normal.getX(i))>.7 ? position.getZ(i) : position.getX(i))/metres;
      uv[i*2+1] = (side ? position.getY(i) : position.getZ(i))/metres;
    }
    geometry.setAttribute('uv',new T.BufferAttribute(uv,2));
  });
}

// Share one transparent Cycles rendering across all crowns. Keep the 3D proxy
// for cast shadows; the trunks and per-tree positions come from the GLB.
async function plant(model, scene) {
  const sites = [], proxies = new Set();
  model.traverse(node => {
    const specs = node.userData.crown_specs;
    if (!Array.isArray(specs)) return;
    for (let i=0;i+5<specs.length;i+=6) {
      const [x,y,z,r,h,tint] = specs.slice(i,i+6);
      sites.push({center:new T.Vector3(x,z+h*.67,-y),r,h,tint});
    }
    node.traverse(child => {
      if (child.isMesh && child.material.name.startsWith('Leaf_')) {
        proxies.add(child.material);
      }
    });
  });
  if (!sites.length) return () => {};
  const map = await new T.TextureLoader().loadAsync('data:image/webp;base64,'+canopy);
  map.colorSpace = T.SRGBColorSpace;
  const mat = new T.MeshBasicMaterial({map,alphaTest:.36,alphaToCoverage:true});
  const crowns = new T.InstancedMesh(new T.PlaneGeometry(),mat,sites.length);
  crowns.frustumCulled = false;
  const tints = [0xa3bc98,0xe4f9c2,0xe8ec9a,0xfdfdb6,0xffcd59,0xff833d,0xa3dfdc];
  sites.forEach(({tint},i)=>crowns.setColorAt(i,new T.Color(tints[tint])));
  scene.add(crowns);
  const matrix = new T.Matrix4(), scale = new T.Vector3();
  return (camera,mode) => {
    // Preserve the solid silhouettes if an entire crown is only a few pixels wide.
    const distant = camera.right*2/camera.zoom > innerWidth*1.25;
    for (const m of proxies) m.colorWrite = m.depthWrite = distant;
    crowns.visible = !distant;
    if (distant) return;
    const top = Math.abs(camera.matrixWorld.elements[9]);
    mat.color.setHex(mode==='夜景'?0x515f7e:mode==='夕照'?0xffbb80:0xffffff);
    sites.forEach(({center,r,h},i)=>{
      scale.set(r*2.68,T.MathUtils.lerp(h*.81,r*2.65,top),1);
      matrix.compose(center,camera.quaternion,scale);
      crowns.setMatrixAt(i,matrix);
    });
    crowns.instanceMatrix.needsUpdate = true;
  };
}

async function loadCampus() {
  let buffer;
  if (lite) {
    // This path does not touch the high-poly model or require *any* decompressor.
    progress('读取轻量体块');
    buffer = bytes($('#lite-model').textContent).buffer;
  } else {
    progress('解压本地模型');
    const compressed = bytes($('#model').textContent);
    if (typeof DecompressionStream === 'function') {
      const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
      buffer = await new Response(stream).arrayBuffer();
    } else {
      buffer = gunzipSync(compressed).buffer;
    }
  }
  $('#model').remove();
  $('#lite-model').remove();
  progress('构建三维场景');
  const model = await new GLTFLoader().parseAsync(buffer, '');
  return model.scene;
}

async function start() {
  progress('读取页面数据');
  ({layout, maps, gallery, canopy} = JSON.parse($('#data').textContent));
  $('#data').remove();
  // A building can have several documented elevations; never discard an earlier view.
  views = new Map();
  for (const v of layout.views || []) {
    if (!v.feature || !gallery[v.name]) continue;
    if (!views.has(v.feature)) views.set(v.feature, []);
    const group = views.get(v.feature);
    if (v.focus_material) group.unshift(v);
    else group.push(v);
  }
  $('h1').textContent = layout.project_name;
  if (lite) {
    document.body.dataset.lite = 'true';
    $('header small').textContent = '轻量导览 · 建筑体块';
  }
  document.title = layout.project_name + ' · 校园三维导览';
  progress('启动 WebGL 2');
  const canvas = $('#campus');
  const context = canvas.getContext('webgl2',{antialias:!lite,alpha:true});
  if (!context) throw Error('WebGL 2 unavailable');
  canvas.addEventListener('webglcontextlost',()=>fail(Error('图形上下文丢失')));
  const renderer = new T.WebGLRenderer({canvas,context,antialias:!lite,alpha:true});
  renderer.setPixelRatio(lite ? 1 : Math.min(2, devicePixelRatio));
  renderer.shadowMap.enabled = !lite;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const model = await loadCampus();
  progress('准备校园材质');
  if (!lite) await finishes(model);
  const scene = new T.Scene();
  scene.add(model);
  const targets = new Map(), materials = new Set(), pickable = [], fine = [];
  model.traverse(obj => {
    if (obj.userData.campus_id) targets.set(obj.userData.campus_id, obj);
    if (!obj.isMesh) return;
    // Mullions, bevelled lettering, etc. are subpixel on the full-campus view.
    const tiny = /^(Aluminium|Petals_|Seats|Panel_Joint|Sign_|Stainless|Flag_Stars|Trainer|Denim)/.test(obj.material.name);
    if (tiny) fine.push(obj);
    obj.castShadow = !tiny;
    obj.receiveShadow = true;
    materials.add(obj.material);
    let node = obj;
    while (node && !node.userData.campus_id) node = node.parent;
    if (node) {
      obj.userData.pickId = node.userData.campus_id;
      pickable.push(obj);
    }
  });
  const features = layout.buildings.filter(b => targets.has(b.id));
  if (features.length !== layout.buildings.length) throw Error('模型和蓝图不匹配');
  const bounds = new T.Box3().setFromObject(model);
  const orientTrees = lite ? () => {} : await plant(model,scene);
  progress('绘制校园首帧');
  const center = bounds.getCenter(new T.Vector3());
  const span = Math.max(...bounds.getSize(new T.Vector3()).toArray());
  const camera = new T.OrthographicCamera(-1,1,1,-1,1,span*6);
  const controls = new OrbitControls(camera, canvas);
  controls.maxPolarAngle = Math.PI*.48;
  controls.minZoom = .42;
  controls.maxZoom = 35;
  controls.zoomToCursor = true;
  const light = new T.DirectionalLight();
  light.castShadow = true;
  light.shadow.mapSize.set(2048,2048);
  Object.assign(light.shadow.camera, {left:-span*.73, right:span*.73, top:span*.73, bottom:-span*.73, far:span*4});
  light.shadow.normalBias = .56;
  light.shadow.bias = -.00024;
  light.target.position.copy(center);
  const ambient = new T.HemisphereLight(0xf4faff,0xffedde);
  scene.add(light,light.target,ambient);
  const floor = new T.Mesh(new T.PlaneGeometry(span*4,span*4),new T.ShadowMaterial({opacity:.17}));
  floor.rotation.x = -Math.PI/2;
  floor.position.set(center.x,bounds.min.y-5,center.z);
  floor.receiveShadow = true;
  scene.add(floor);
  // Multiple control changes, resizing and lighting often happen in the same frame.
  let pending = false;
  function draw() {
    if (pending || failed) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      if (failed) return;
      try {
        camera.updateMatrixWorld();
        orientTrees(camera, $('select').value);
        const close = camera.right * 2 / camera.zoom < span*.52;
        for (const obj of fine) obj.visible = close;
        renderer.render(scene,camera);
        if (context.isContextLost()) throw Error('图形上下文丢失');
        if (!canvas.dataset.ready) {
          clearTimeout(timer);
          $('#status').hidden = true;
          $('#status').dataset.phase = '三维绘制';
          canvas.dataset.ready = 'true';
          for (const el of [nav, $('#search'), $('aside'), $('#light')]) el.hidden = false;
        }
      } catch (error) { fail(error); }
    });
  }
  function lighting() {
    const mode = $('select').value;
    const night = mode === '夜景', warm = mode === '夕照';
    document.body.dataset.mode = mode;
    if (entryView && !night) {
      // Afternoon light from the plaza, rather than backlighting the recessed door.
      light.position.set(-1, warm ? .42 : .82, -.12);
    } else light.position.set(warm ? -1 : .85, warm ? .5 : 1.25, .62);
    light.position.normalize().multiplyScalar(span*2).add(center);
    light.color.setHex(night ? 0x91bfff : warm ? 0xffb45e : 0xfff0d8);
    light.intensity = night ? .55 : warm ? 3.65 : 2.42;
    ambient.intensity = night ? .25 : warm ? 1.32 : 1.81;
    for (const m of materials) {
      if (m.envMap) m.envMapIntensity = night ? .13 : warm ? .71 : 1.08;
      if (/Glass_Azure|Lamp|Sign_/.test(m.name)) m.emissive.setHex(night ? 0xffae4a : 0);
    }
    renderer.shadowMap.needsUpdate = true;
    draw();
  }
  const nav = $('nav'), info = $('#info'), results = $('#results'), input = $('input');
  let selected, entryView = false;
  const outline = layout.boundary_xy || [
    [bounds.min.x,-bounds.min.z],[bounds.min.x,-bounds.max.z],
    [bounds.max.x,-bounds.min.z],[bounds.max.x,-bounds.max.z],
  ];
  function frameCampus() {
    // Fit the projected outline, not the unrotated world bounding box.
    camera.updateMatrixWorld();
    const corners = outline.flatMap(([x,y])=>[bounds.min.y,bounds.max.y].map(z=>
      new T.Vector3(x,z,-y).applyMatrix4(camera.matrixWorldInverse)));
    const rect = new T.Box3().setFromPoints(corners);
    const size = rect.getSize(new T.Vector3());
    const offset = rect.getCenter(new T.Vector3());
    offset.z = 0;
    offset.applyQuaternion(camera.quaternion);
    controls.target.add(offset);
    camera.position.add(offset);
    camera.zoom = Math.min(2*camera.right/size.x*.94,2*camera.top/size.y*.8);
    camera.updateProjectionMatrix();
    controls.update();
  }
  function frameSides() {
    camera.clearViewOffset();
    if (!selected || sides.hidden || innerWidth > 870) return;
    // On phones the steps must remain between the search field and the info card.
    const top = $('#search').getBoundingClientRect().bottom+10;
    const horizontal = innerWidth>=520 && innerHeight<=495;
    const bottom = (horizontal ? nav : info).getBoundingClientRect().top-12;
    if (bottom-top < 120) return;
    const available = (bottom-top) / innerHeight;
    const projected = (selected.height || 18) + Math.max(...selected.size_wh)*(entryView ? .26 : .49);
    camera.zoom = Math.min(camera.zoom, available*2*camera.top/projected);
    const shift = horizontal ? (innerWidth-info.getBoundingClientRect().right-$('#plus').getBoundingClientRect().left)/2 : 0;
    camera.setViewOffset(innerWidth,innerHeight,shift,(innerHeight-top-bottom)/2,innerWidth,innerHeight);
  }
  function resize() {
    renderer.setSize(innerWidth,innerHeight,false);
    const aspect = innerWidth/innerHeight;
    const width = span*Math.max(1.09, .88*aspect);
    Object.assign(camera, {left:-width/2, right:width/2, top:width/2/aspect, bottom:-width/2/aspect});
    frameSides();
    camera.updateProjectionMatrix();
    draw();
  }
  const sides = $('#sides');
  function focus(b, index=0) {
    const group = views.get(b?.id) || [];
    const view = group[index];
    const wasEntry = entryView;
    entryView = b?.template === "library" && Boolean(view?.focus_material);
    if (selected !== b) {
      sides.hidden = group.length < 2;
      sides.replaceChildren();
      if (!sides.hidden) group.forEach((v, i) => {
        const btn = document.createElement('button');
        btn.textContent = v.tab || v.caption || v.name;
        btn.onclick = () => focus(b,i);
        sides.append(btn);
      });
    }
    Array.from(sides.children).forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===index)));
    selected = b;
    document.body.classList.toggle("focused", Boolean(b));
    const target = b ? new T.Box3().setFromObject(targets.get(b.id)).getCenter(new T.Vector3()) : center.clone();
    // Place the gate below centre so the axial view includes the hall rather than
    // reserving a third of the screen for the empty space outside the model.
    if (b?.stone_wh) target.z -= b.size_wh[0]*.42;
    const angles = {library:[1,.37,.64], auditorium:[.28,.33,1], gate:[0,.27,1], track:[.68,.98,1], arc:[-1,.36,.66]};
    let dir = b ? angles[b.template] || [.36,.75,1] : [-.42,.98,1];
    if (group.length > 1 && view.eye) {
      // Match the rendered side, but stay above the neighbouring buildings in the orbit view.
      const x = view.eye[0]-b.xy[0], y = view.eye[1]-b.xy[1];
      dir = [x, Math.hypot(x,y)*(entryView ? .175 : .37), -y];
    }
    camera.position.set(...dir).normalize().multiplyScalar(span*2).add(target);
    controls.target.copy(target);
    const extent = b ? Math.max(...b.size_wh,b.height || 0,44) * (b.template === 'arc' ? .64 : 1) : span;
    const scale = b?.stone_wh ? 1.12 : entryView ? 1.19 : view ? 1.64 : 2.2;
    camera.zoom = b ? Math.min(controls.maxZoom, 2*camera.right/(extent*scale),
                               2*camera.top/(extent*(b.template==='gate' ? .85 : scale))) : 1;
    camera.updateProjectionMatrix();
    controls.update();
    if (!b) frameCampus();
    for (const button of nav.children) button.setAttribute('aria-pressed',String(button.value === (b?.id || '')));
    info.hidden = !b;
    if (b) {
      detail.hidden = !view;
      if (view) {
        $('#detail img').src = 'data:image/jpeg;base64,' + gallery[view.name];
        $('#caption').textContent = view.caption || b.name;
        full.alt = (view.caption || b.name) + '近景渲染';
      }
      $('#info small').textContent = categories[b.cat] || '校园设施';
      $('#info h2').textContent = b.name || b.id;
      const ground = ['courts','track','gate'].includes(b.template);
      const metric = ground ? b.size_wh.map(Math.round).join(' × ') : Math.round(b.height || 18);
      $('#info p').textContent = b.stone_wh ? `校名石宽约 ${Math.round(b.stone_wh[0])} 米 · 估算` : ground ? `场地约 ${metric} 米` : `模型高度约 ${metric} 米`;
    }
    results.hidden = true;
    input.value = '';
    input.blur();
    frameSides();
    if (entryView !== wasEntry) lighting();
    draw();
  }
  function featureButton(b, extra=false) {
    const btn = document.createElement('button');
    const label = b ? b.name || b.id : '全校';
    const short = {'滨江大礼堂':'大礼堂','大学生活动中心':'活动中心','主体育场':'体育场'}[label];
    if (!extra && short) {
      btn.setAttribute('aria-label', label);
      const longName = document.createElement('span'), shortName = document.createElement('span');
      longName.className = 'long';
      shortName.className = 'short';
      longName.textContent = label;
      shortName.textContent = short;
      btn.append(longName, shortName);
    } else btn.textContent = label;
    btn.value = b?.id || '';
    if (extra) {
      const kind = document.createElement('small');
      kind.textContent = categories[b.cat] || '设施';
      btn.append(kind);
    }
    btn.onclick = () => focus(b);
    return btn;
  }
  nav.append(featureButton(), ...features.filter(b=>b.tier==='hero').map(b=>featureButton(b)));
  const normalize = s => s.toLowerCase().trim().replaceAll('拾壹','11').replaceAll('拾','10')
    .replace(/[壹贰叁肆伍陆柒捌玖]/g, c => '壹贰叁肆伍陆柒捌玖'.indexOf(c)+1);
  function search() {
    const q = normalize(input.value);
    const matches = features.filter(b=>[b.name,b.short_name,b.id,...(views.get(b.id) || []).map(v=>v.caption)]
      .some(s=>s && normalize(s).includes(q)));
    results.replaceChildren(...matches.map(b=>featureButton(b,true)));
    if (!matches.length) {
      const hint = document.createElement('p');
      hint.textContent = '没有匹配的地点，请换个关键词';
      results.append(hint);
    }
    results.hidden = false;
  }
  input.onfocus = input.oninput = search;
  input.onkeydown = event => { if (event.key === 'Enter' && !event.isComposing && event.keyCode !== 229) results.querySelector('button')?.click(); };
  document.addEventListener('pointerdown', e => { if (!$('#search').contains(e.target)) results.hidden=true; });
  document.addEventListener('keydown', e => {
    if ($('#plan').open || picture.open) return;
    if (e.key === '/' && e.target !== input) { e.preventDefault(); input.focus(); }
    if (e.key === 'Escape') {
      if (!results.hidden) { results.hidden = true; input.blur(); }
      else if (selected) focus();
    }
  });
  const ray = new T.Raycaster();
  let startPoint;
  canvas.addEventListener('pointerdown', e => { startPoint = [e.clientX,e.clientY]; });
  canvas.addEventListener('pointerup', e => {
    if (!startPoint || Math.hypot(e.clientX-startPoint[0],e.clientY-startPoint[1]) > 5) return;
    ray.setFromCamera(new T.Vector2(e.clientX/innerWidth*2-1, 1-e.clientY/innerHeight*2),camera);
    const hit = ray.intersectObjects(pickable,false)[0];
    if (hit) focus(features.find(b=>b.id === hit.object.userData.pickId));
  });
  function zoom(factor) {
    camera.zoom = T.MathUtils.clamp(camera.zoom*factor,controls.minZoom,controls.maxZoom);
    camera.updateProjectionMatrix();
    draw();
  }
  $('#plus').onclick = () => zoom(1.3);
  $('#minus').onclick = () => zoom(1/1.3);
  $('#info button').onclick = () => focus();
  $('select').onchange = lighting;
  resize();
  focus();
  lighting();
  controls.addEventListener('change',draw);
  window.addEventListener('resize', () => { resize(); if (!selected) frameCampus(); });
}

start().catch(fail);
