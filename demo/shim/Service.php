<?php
// Minimal stand-in for the old solr-php-client library: same class name and
// search() signature that search.php calls, talking to Solr's JSON API.
class Apache_Solr_Service
{
    private $base;

    public function __construct($host, $port, $path)
    {
        $this->base = "http://$host:$port" . rtrim($path, '/');
    }

    public function search($query, $offset = 0, $limit = 10, $params = array())
    {
        $params = array_merge(array(
            'q' => $query,
            'start' => $offset,
            'rows' => $limit,
            'df' => '_text_',
            'wt' => 'json',
        ), $params);
        $raw = file_get_contents($this->base . '/select?' . http_build_query($params));
        if ($raw === false) {
            throw new Exception('Solr request failed');
        }
        return json_decode($raw);
    }
}
