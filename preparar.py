"""Conversión específica de los dos archivos XDR de Complete Journey. Verifica estructura y lectura de retorno."""
import sys
if not __debug__: raise RuntimeError("Ejecuta sin -O para validar los archivos")

def productos():
    import pathlib, lzma, gzip, bz2, struct
    b = pathlib.Path('datos/products.rda').read_bytes()
    d = (gzip.decompress if b.startswith(b'\x1f') else lzma.decompress if b.startswith(b'\xfd') else bz2.decompress if b.startswith(b'BZ') else bytes)(b)
    import csv
    p = 51
    names = 'product_id manufacturer_id department brand product_category product_type package_size'.split()
    cols = []
    for name in names:
        (t, n) = struct.unpack_from('>II', d, p)
        p += 8
        print(name, t, n)
        assert n == 92331
        a = []
        if t == 16:
            for _ in range(n):
                (tag, s) = struct.unpack_from('>Ii', d, p)
                p += 8
                assert tag & 255 == 9 and -1 <= s < 2000
                a.append('' if s < 0 else d[p:p + s].decode())
                p += max(s, 0)
        elif t == 781:
            a = [{1: 'National', 2: 'Private', -2147483648: ''}[x] for x in struct.unpack_from('>' + str(n) + 'i', d, p)]
            p = d.index(struct.pack('>II', 16, n), p + 4 * n)
        elif t == 14:
            a = [str(int(x)) for x in struct.unpack_from('>' + str(n) + 'd', d, p)]
            p += 8 * n
        else:
            print(d[p:p + 75])
            break
        cols.append(a)
    assert len(cols) == 7
    rows = list(zip(*cols))
    print('Productos únicos:', len(set(cols[0])))
    assert len(set(cols[0])) == n and all(cols[0])
    path = pathlib.Path('datos/products.csv')
    with path.open('w', encoding='utf8', newline='') as f:
        csv.writer(f).writerows([names] + rows)
    with path.open(encoding='utf8', newline='') as f:
        assert list(csv.reader(f)) == [names] + list(map(list, rows))
    print(path.absolute(), len(path.read_bytes().splitlines()))

def transacciones():
    import gzip
    import numpy as np, pandas as pd, struct, sys, os
    from pathlib import Path
    data = gzip.decompress(Path('datos/transactions.rds').read_bytes())
    assert data[:6] == b'X\n\x00\x00\x00\x03'
    pos = 23
    assert struct.unpack_from('>II', data, pos) == (787, 11)
    pos += 8
    keys = 'household_id store_id basket_id product_id quantity sales_value retail_disc coupon_disc coupon_match_disc week transaction_timestamp'.split()
    assert b''.join((struct.pack('>II', 262153, len(k)) + k.encode() for k in keys)) == data[-(sum(map(len, keys)) + 88 + 4):-4]
    cols = {}
    for k in keys:
        (tp, n) = struct.unpack_from('>II', data, pos)
        print(k, tp, n, flush=True)
        assert n == 1469307
        pos += 8
        if tp == 16:
            a = []
            for j in range(n):
                (tag, s) = struct.unpack_from('>Ii', data, pos)
                assert tag == 262153 and 0 < s < 50
                pos += 8
                a.append(sys.intern(data[pos:pos + s].decode()))
                pos += s
            cols[k] = a
        else:
            assert tp & 255 in (13, 14)
            code = 'i4' if tp & 255 == 13 else 'f8'
            arr = np.frombuffer(data, '>' + code, count=n, offset=pos).astype(code)
            pos += arr.nbytes
            assert np.isfinite(arr).all() and min(arr) > -2 ** 31
            print(min(arr), max(arr))
            if k in ('quantity', 'week'):
                assert (arr == arr.astype(int)).all()
                arr = arr.astype(int)
            elif k != 'transaction_timestamp':
                assert (abs(arr - np.round(arr, 2)) < 1e-05).all()
            cols[k] = arr
    assert b'America/New_York' in data[pos:pos + 150]
    df = pd.DataFrame(cols)
    df['transaction_timestamp'] = pd.to_datetime(df.transaction_timestamp, unit='s', utc=True)
    print(df.nunique(), df.transaction_timestamp.min(), df.transaction_timestamp.max(), df.sales_value.sum(), flush=True)
    print('ambiguous', df.groupby('basket_id')[['household_id', 'store_id']].nunique().max())
    df.to_csv('datos/transactions.csv.gz', compression={'method': 'gzip', 'compresslevel': 3}, index=False, date_format='%Y-%m-%d %H:%M:%S+00:00', float_format='%.2f', chunksize=40000, lineterminator='\n')
    rd = pd.read_csv('datos/transactions.csv.gz', dtype={k: 'str' for k in keys[:4]})
    rd.transaction_timestamp = pd.to_datetime(rd.transaction_timestamp, utc=True)
    pd.testing.assert_frame_equal(df, rd, check_dtype=False)
    print('Verificado', os.stat('datos/transactions.csv.gz').st_size)

if __name__ == "__main__":
    productos()
    transacciones()
