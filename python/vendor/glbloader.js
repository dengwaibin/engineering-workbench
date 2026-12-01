/**
 * 最小 GLB 加载器（无外部依赖，直接解析 GLB 二进制）。
 * GLB 格式：12 字节头（magic "glTF" + version + totalLength）
 * 随后若干 chunk：每块 4 字节 length + 4 字节 type + data。
 * type "JSON" 是 glTF 描述，"BIN\0" 是二进制几何数据。
 * 用法: THREE.GLBLoader.load(url, onLoad)
 */
THREE.GLBLoader = function (manager) {
    this.manager = (manager !== undefined) ? manager : THREE.DefaultLoadingManager;
};

THREE.GLBLoader.prototype.load = function (url, onLoad, onProgress, onError) {
    var loader = new THREE.FileLoader(this.manager);
    loader.setResponseType('arraybuffer');
    loader.setRequestHeader(this.requestHeader);
    loader.setPath(this.path);
    loader.load(url, function (arrayBuffer) {
        try {
            var result = THREE.GLBLoader.parse(arrayBuffer);
            onLoad(result);
        } catch (e) {
            if (onError) { onError(e); } else { console.error(e); }
        }
    }, onProgress, onError);
};

THREE.GLBLoader.parse = function (arrayBuffer) {
    var view = new DataView(arrayBuffer);
    var magic = String.fromCharCode(view.getUint8(0), view.getUint8(1), view.getUint8(2), view.getUint8(3));
    if (magic !== 'glTF') {
        throw new Error('Invalid GLB: magic = ' + magic);
    }
    var totalLength = view.getUint32(8, true);

    var offset = 12;
    var gltf = {};
    var binChunk = null;

    while (offset < totalLength) {
        var chunkLength = view.getUint32(offset, true);
        var chunkType = String.fromCharCode(view.getUint8(offset + 4), view.getUint8(offset + 5), view.getUint8(offset + 6), view.getUint8(offset + 7));
        var dataStart = offset + 8;
        if (chunkType === 'JSON') {
            var jsonStr = '';
            for (var i = 0; i < chunkLength; i++) {
                jsonStr += String.fromCharCode(view.getUint8(dataStart + i));
            }
            gltf = JSON.parse(jsonStr);
        } else if (chunkType === 'BIN\x00') {
            binChunk = new Uint8Array(arrayBuffer, dataStart, chunkLength);
        }
        offset = dataStart + chunkLength;
    }

    var scene = new THREE.Scene();
    var buffers = gltf.buffers || [];
    var accessors = gltf.accessors || [];
    var bufferViews = gltf.bufferViews || [];
    var meshes = gltf.meshes || [];
    var materials = gltf.materials || [];

    function getBufferData(bufferIndex) {
        var buffer = buffers[bufferIndex];
        if (!buffer) return null;
        if (buffer.uri) {
            var base64 = buffer.uri.replace(/^data:[^,]*,/, '');
            var bin = atob(base64);
            var arr = new Uint8Array(bin.length);
            for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
            return arr;
        }
        return binChunk;
    }

    function getAccessorData(accessorIndex) {
        var acc = accessors[accessorIndex];
        if (!acc) return null;
        var bv = bufferViews[acc.bufferView];
        if (!bv) return null;
        var buf = getBufferData(bv.buffer);
        if (!buf) return null;
        var start = (acc.byteOffset || bv.byteOffset || 0);
        var count = acc.count;
        var type = acc.type;
        var numComp = 1;
        switch (type) {
            case 'SCALAR': numComp = 1; break;
            case 'VEC2': numComp = 2; break;
            case 'VEC3': numComp = 3; break;
            case 'VEC4': numComp = 4; break;
            case 'MAT4': numComp = 16; break;
        }
        var componentBytes = (acc.componentType === 5126) ? 4 : ((acc.componentType === 5123 || acc.componentType === 5122) ? 2 : 1);
        var out = new Float32Array(count * numComp);
        var dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
        var stride = acc.byteStride || (numComp * componentBytes);
        for (var i = 0; i < count; i++) {
            for (var c = 0; c < numComp; c++) {
                var byteOff = start + i * stride + c * componentBytes;
                if (acc.componentType === 5126) {
                    out[i * numComp + c] = dv.getFloat32(byteOff, true);
                } else if (acc.componentType === 5123) {
                    out[i * numComp + c] = dv.getUint16(byteOff, true);
                } else if (acc.componentType === 5122) {
                    out[i * numComp + c] = dv.getInt16(byteOff, true);
                } else if (acc.componentType === 5125) {
                    out[i * numComp + c] = dv.getUint32(byteOff, true);
                } else if (acc.componentType === 5121) {
                    out[i * numComp + c] = dv.getUint8(byteOff);
                } else if (acc.componentType === 5120) {
                    out[i * numComp + c] = dv.getInt8(byteOff);
                }
            }
        }
        return out;
    }

    // 预建所有 mesh 的 geometry
    function buildMesh(meshIndex) {
        var meshDef = meshes[meshIndex];
        if (!meshDef) return null;
        var group = new THREE.Group();
        (meshDef.primitives || []).forEach(function (prim) {
            var geo = new THREE.BufferGeometry();
            var positions = getAccessorData(prim.attributes.POSITION);
            if (!positions) return;
            geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
            var normals = prim.attributes.NORMAL !== undefined ? getAccessorData(prim.attributes.NORMAL) : null;
            if (normals) geo.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
            var indices = prim.indices !== undefined ? getAccessorData(prim.indices) : null;
            if (indices) geo.setIndex(new THREE.BufferAttribute(indices, 1));
            var mat = new THREE.MeshStandardMaterial({ color: 0xcccccc, metalness: 0.1, roughness: 0.7 });
            if (prim.material !== undefined && materials[prim.material]) {
                var pbr = materials[prim.material].pbrMetallicRoughness;
                if (pbr && pbr.baseColorFactor) {
                    mat.color.setRGB(pbr.baseColorFactor[0], pbr.baseColorFactor[1], pbr.baseColorFactor[2]);
                }
            }
            group.add(new THREE.Mesh(geo, mat));
        });
        return group;
    }

    // 遍历 nodes，按 node.mesh 索引挂载
    function applyNodes(nodes, parent) {
        (nodes || []).forEach(function (nodeDef) {
            var obj = new THREE.Object3D();
            if (nodeDef.name) obj.name = nodeDef.name;
            if (nodeDef.mesh !== undefined) {
                var meshGroup = buildMesh(nodeDef.mesh);
                if (meshGroup) {
                    // 应用 node 变换到 meshGroup
                    if (nodeDef.matrix) {
                        var m = new THREE.Matrix4().fromArray(nodeDef.matrix);
                        meshGroup.matrix.copy(m);
                        meshGroup.matrix.decompose(meshGroup.position, meshGroup.quaternion, meshGroup.scale);
                    } else {
                        if (nodeDef.translation) meshGroup.position.fromArray(nodeDef.translation);
                        if (nodeDef.rotation) meshGroup.quaternion.fromArray(nodeDef.rotation);
                        if (nodeDef.scale) meshGroup.scale.fromArray(nodeDef.scale);
                    }
                    parent.add(meshGroup);
                    return;
                }
            }
            if (nodeDef.children) {
                applyNodes(nodeDef.children, obj);
            }
            if (nodeDef.matrix) {
                var m2 = new THREE.Matrix4().fromArray(nodeDef.matrix);
                obj.matrix.copy(m2);
                obj.matrix.decompose(obj.position, obj.quaternion, obj.scale);
            } else {
                if (nodeDef.translation) obj.position.fromArray(nodeDef.translation);
                if (nodeDef.rotation) obj.quaternion.fromArray(nodeDef.rotation);
                if (nodeDef.scale) obj.scale.fromArray(nodeDef.scale);
            }
            parent.add(obj);
        });
    }

    applyNodes(gltf.nodes, scene);

    return { scene: scene, gltf: gltf };
};
